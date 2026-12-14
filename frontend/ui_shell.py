# coding=UTF-8
"""This module is an interface to the base frontend classes."""
from utilities.i18n import _, N_
from utilities import logsetup
log=logsetup.getlog(__name__)
import sys
import collections
import re
import datetime
from frontend import ui
from frontend import composites
from frontend import visibility
from utilities.utilities import *
from utilities import file, logsetup, htmlfns, executables
from io_put import lift
from backend import langtags
from backend.reporting.generator import Report
import langcodes
import settings

from utilities.error_handler import notify_error as ErrorNotice

from utilities import rx
from backend.core.report_mixins import Multislice, Multicheck
from backend.core.lexicon import Tone, Segments, WordCollection, Parse
from backend.core.analysis import Analysis, StatusDict, SyllableSliceDict
from backend.core import templates
from io_put.cawl import loadCAWL


def _option_dialog(parent, title, text, optionlist, command,
                   scrolling=True, row=1, wait=False, **kwargs):
    """Create a standard option-selection dialog window.

    Args:
        parent: parent window for the dialog
        title: window title string
        text: label text (question/prompt)
        optionlist: list of options for the selection widget
        command: callback when an option is selected
        scrolling: True for ScrollingListBox, False for ListBox
        row: grid row for the selection widget (default 1)
        wait: if True, call wait_window before returning
        **kwargs: extra kwargs passed to the selection widget constructor

    Returns:
        The dialog window.
    """
    window = ui.Window(parent, title=title)
    ui.Label(window.frame, text=text).grid(column=0, row=0)
    frame_cls = ui.ScrollingListBox if scrolling else ui.ListBox
    buttonFrame = frame_cls(window.frame,
                            optionlist=optionlist,
                            command=command,
                            window=window,
                            column=0, row=row,
                            **kwargs)
    if wait:
        window.wait_window(window)
    return window


class HasMenus():
    def helpnewinterface(self):
        title=_("{azt} Dictionary and Orthography Checker") \
                .format(azt=self.program.name)
        window=ui.Window(self, title=title)
        text=_("{name} has a new interface, starting mid January 2022. You "
                "should still be able to do everything you did before, though "
                "you will probably get to each function a bit differently "
                "—hopefully more intuitively."
                "\nTasks are organized into Data Collection and Analysis, "
                "and you can switch between them with the button in the upper "
                "right of the main {name} window."
                "\nEither window allows you to run reports."
                "").format(name=self.program.name)
        url='{}/TASKS.md'.format(self.program.docsurl)
        webtext=_("For more information on {name} tasks, please check out the "
                "documentation at {url} ").format(name=self.program.name,url=url)
        ui.Label(window.frame, image=self.frame.theme.photo['icon'],
                text=title, font='title',compound='bottom',
                row=0,column=0,sticky='we'
                )
        l=ui.Label(window.frame, text=text, padx=50,
                wraplength=int(self.winfo_screenwidth()/2),
                row=1,column=0,pady=(50,0),sticky='we'
                )
        webl=ui.Label(window.frame, text=webtext, padx=50,
                wraplength=int(self.winfo_screenwidth()/2),
                row=2,column=0,sticky='we'
                )
        webl.bind("<Button-1>", lambda e: openweburl(url))
    def helpabout(self):
        title=(_("{azt} Dictionary and Orthography Checker").format(azt=self.program.name))
        window=ui.Window(self, title=title)
        version=self.program.version
        ui.Label(window.frame,
                text=_("version: {version}").format(version=version),
                anchor='c',padx=50,
                row=1,column=0,sticky='we'
                        )
        versiondate=_("updated to {date} ({relative_date})").format(
                        date=self.program.source_repo.lastcommitdate(),
                        relative_date=self.program.source_repo.lastcommitdaterelative())
        ui.Label(window.frame,
                text=versiondate,
                anchor='c',padx=50,
                row=2,column=0,sticky='we'
                        )
        text=_("{name} is a computer program that accelerates community"
                "-based language development by facilitating the sorting of a "
                "beginning dictionary by vowels, consonants and tone.\n"
                "It does this by presenting users with sets of words from a "
                "LIFT dictionary database, one part of speech and syllable "
                "profile at a time. These words are sorted into groups based "
                "on consonants, vowels, and tone. \nTone frames are "
                "customizable and stored in the database for each word, "
                "allowing for a number of approaches to collecting this data. "
                "A tone report aids the drafting of underlying categories by "
                "grouping words based on sorting across tone frames. \n{name} then "
                "allows the user to record a word in each of the frames where "
                "it has been sorted, storing the recorded audio file in a "
                "directory, with links to each file in the dictionary database."
                " Recordings can be made up to 192khz/32float, according to "
                "your recording equipment’s capacity.").format(
                                                    name=self.program.name)
        webtext=_("For help with this tool, please check out the documentation "
                "at {url} ").format(url=self.program.url)
        mailtext=_("or write me at {email}.").format(email=self.program.Email)
        ui.Label(window.frame, text=title,
                font='title',anchor='c',padx=50,
                row=0,column=0,sticky='we')
        f=ui.ScrollingFrame(window.frame,
                            row=3,column=0,sticky='we')
        ui.Label(f.content, image=self.frame.theme.photo['small'],
                text='',
                row=0,column=0,sticky='we'
                )
        l=ui.Label(f.content, text=text, padx=50,
                wraplength=int(self.winfo_screenwidth()/2),
                row=1,column=0,pady=(50,0),sticky='we'
                )
        webl=ui.Label(f.content, text=webtext, padx=50,#pady=50,
                wraplength=int(self.winfo_screenwidth()/2),
                row=2,column=0,sticky='we'
                )
        maill=ui.Label(f.content, text=mailtext, padx=50,#pady=50,
                wraplength=int(self.winfo_screenwidth()/2),
                row=3,column=0,sticky='we'
                )
        webl.bind("<Button-1>", lambda e: openweburl(self.program.url))
        ui.ToolTip(webl, _("See {azt} online").format(azt=self.program.name))
        murl='mailto:{}?subject= {} question'.format(self.program.Email,
                                                    self.program.name)
        maill.bind("<Button-1>", lambda e: openweburl(murl))
        ui.ToolTip(maill, _("Send me an Email (from your mail client)"))
    # NO updateazt() AFTER THE SWITCH (pre-workshop audit, 2026-10-13). The
    # switch is hard_checkout, which already fetched and reset to the
    # published branch. The extra Update ran on a THREAD while restart() went
    # ahead at once, so the new copy could start mid-git — and that Update
    # was a pull, i.e. a merge (see GitReadOnly.update_by_reset). Companion
    # repos are refreshed by the next Help → Update.
    def _store_webview_default(self,key):
        """The screens this version uses by default, kept per machine in
        preproject.json and read at the next start (utilities.ui_backend).
        Written HERE, when switching versions (Kent, 2026-10-13): the
        branch is known at this moment, so startup never has to read git."""
        try:
            file._app_settings().app.set_webview(getattr(self.program,key))
        except Exception as e:
            log.info("could not store the webview default ({!r})".format(e))
    def reverttomainazt(self,event=None):
        #This doesn't care which (test) version one is on
        r=self.program.source_repo.reverttomain()
        log.info("reverttomainazt: {}".format(r))
        if r:
            self._store_webview_default('webview_main')
            self.program.restart()
    def trytestazt(self,event=None):
        #This only goes to the test version at the top of this file
        r=self.program.source_repo.testversion()
        log.info("trytestazt: {}".format(r))
        if r:
            self._store_webview_default('webview_test')
            self.program.restart()
    def _removemenus(self,event=None):
        # log.info(_("Hiding menus? (vars={vars}, self:{self}, event={event})")
        #             .format(vars=vars(self), self=self, event=event))
        if hasattr(self,'menubar'):
            self.menubar.destroy()
            # log.info(_("now {vars}").format(vars=vars(self)))
            self.menu=False
            # log.info(_("now {vars}").format(vars=vars(self)))
            self.setcontext()
        log.info(_("done with _removemenus"))
    def _setmenus(self,event=None):
        # check=self.check
        log.info(_("Showing menus"))
        self.menubar=Menus(self)
        self.config(menu=self.menubar)
        self.menu=True
        self.setcontext()
        self.unbind_all('<Enter>')
    def setcontext(self):
        self.context.menuinit() #This is a ContextMenu() method
        if not hasattr(self,'menu') or not self.menu:
            self.context.menuitem(_("Show Menus"),self._setmenus)
        else:
            self.context.menuitem(_("Hide Menus"),self._removemenus)

class Menus(ui.Menu):
    """this is the overall menu set, from which each will be selected."""
    def command(self,parent,label,cmd):
        parent.add_command(label=label, command=cmd)
    def cascade(self,parent,label,newmenuname,index=False):
        setattr(self,newmenuname, ui.Menu(parent, tearoff=0))
        if index is not False:
            parent.insert_cascade(label=label,
                                    menu=getattr(self,newmenuname),
                                    index=index)
        else:
            parent.add_cascade(label=label, menu=getattr(self,newmenuname))
    # def setmenus(self):
    #     self.menubar = ui.Menu(self)
    # THE "CHANGE" MENU (change/languages/parameterslice) WAS REMOVED
    # 2026-10-19: nothing built it — `__init__` builds only Advanced and Help
    # — and every choice it offered (languages, part of speech, check type,
    # syllable profile, tone frame, check, group) is on the status page's
    # prose lines. Kent: "drop the change menu".
    def fill_db_images(self):
        # No do_wait kwarg: Lift.fill_db_images takes none, so passing it raised
        # TypeError and Advanced ▸ Fill CAWL Images did nothing at all (field
        # 2026-07-30). The wait belongs to the CALLER anyway — it's opened on the
        # line above, and drive_work closes it on StopIteration.
        self.program.tk_root.wait(msg=_("Filling images..."))
        self.program.tk_root.drive_work(
            self.program.db.fill_db_images())
    def do(self):
        domenu = ui.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label=_("Do"), menu=domenu)
        self.cascade(domenu, _("Reports"), 'reportmenu')
        if self.program.me:
            self.command(self.reportmenu,label=_("Consultant check"),
                        cmd=self.parent.consultantcheck)
        self.reportmenu.add_separator()
        self.command(self.reportmenu, label=_("Report by tone group"),
                        cmd=self.parent.tonegroupreport)
        self.command(self.reportmenu, label=_("Comprehensive report"),
                        cmd=self.parent.tonegroupreportcomprehensive)
        self.command(self.reportmenu, label=_("Report by location in word"),
                        cmd=lambda: self.parent.tonegroupreport(bylocation=True))

        self.reportmenu.add_separator()
        self.command(self.reportmenu, label=_("Summary report (Vowels)"),
                        cmd=lambda: self.parent.basicreport(cvtstodo=['V']))
        self.command(self.reportmenu, label=_("Summary report (Consonants)"),
                        cmd=lambda: self.parent.basicreport(cvtstodo=['C']))
        self.command(self.reportmenu, label=_("Summary report (Segments)"),
                        cmd=lambda: self.parent.basicreport(cvtstodo=['C','V']))

        if getattr(self.parent, 'is_record_task', False):
            recordmenu = ui.Menu(self.menubar, tearoff=0)
            # Matches the window's own title, renamed 2026-09-15 — a menu
            # entry that names a different page than the one it opens is a
            # small lie the user has to reconcile.
            self.command(recordmenu, label=_("Sound Settings"),
                            cmd=self.parent.mikecheck)
            self.command(recordmenu, label=_("Record tone group examples"),
                            cmd=self.parent.showtonegroupexs)
            self.command(recordmenu, label=_("Record entries for CAWL tags"),
                            cmd=self.parent.showentryformstorecord)
            self.command(recordmenu, label=_("Record meanings for CAWL tags"),
                            cmd=self.parent.showsenseswithexamplestorecord)
            domenu.add_cascade(label=_("Recording"), menu=recordmenu)
        if hasattr(self.parent, 'redo_join'):
            self.command(domenu, label=_("Join Groups"),
                            cmd=self.parent.redo_join)
        """Advanced"""
    def redoadvanced(self):
        log.info("Redoing the Advanced menu")
        title=_("Advanced")
        i=self.index(title)
        # log.info(f"Advanced is currently index {i}")
        # self.parent.withdraw()
        self.delete(_("Advanced"))
        # self.advancedmenu.destroy()
        self.advanced(index=i)
        self.parent.update_idletasks()
        # self.parent.deiconify()
    def advanced(self,index=False):
        self.cascade(self,_("Advanced"),'advancedmenu',index=index)
        options=[(_("Change to another Database (Restart)"),
                            self.program.taskchooser.changedatabase)]
        if getattr(self.program,'lexicon_filename',None):
            options.append((_("Back to the main lexicon"),
                            lambda event=None: self.program.use_lexicon(None)))
        options+=[(_("Digraph and Trigraph settings"),
                            self.program.settings.askaboutpolygraphs),
                (_("Segment Interpretation Settings"),
                            self.program.ui_settings.setSdistinctions),
                (_("Remake Status file (All: several minutes)"),
                            self.program.settings.reloadstatusdata),
                (_("Remake Status file (just this category)"),
                            self.program.settings.reloadstatusdatabycvtps),
                (_("Remake Status file (just this profile)"),
                        self.program.settings.reloadstatusdatabycvtpsprofile),
                (_("Fill CAWL Images"), self.fill_db_images),
                # Bulk ASR moved INTO the ASR settings window (Kent
                # 2026-07-13): launching it from here skipped the language
                # selection and swept in English only.
                ]
        for m in options:
            self.command(self.advancedmenu,
                        label=_(m[0]),
                        cmd=m[1]
                        )
        self.collaboration()
        if getattr(self.parent,'is_sound_task',False):
            self.sound()
            if getattr(self.parent,'is_record_task',False):
                self.record()
        if getattr(self.parent,'is_sort_task',False):
            self.sort()
    def collaboration(self):
        """Advanced-menu section for the collab-daemon opt-in (per-
        project cutover switch; backend/core/collab.py). Shows
        Connect when the project is on the legacy path, Disconnect
        (+ a Sync-now convenience) when a session is active. Either
        change takes effect at the next restart of the program."""
        self.advancedmenu.add_separator()
        if getattr(self.program,'collab',None):
            self.command(self.advancedmenu,
                    label=_("Synchronize with your team now"),
                    cmd=self.collab_sync_now)
            self.command(self.advancedmenu,
                    label=_("Collaboration status"),
                    cmd=self.collab_status)
            self.command(self.advancedmenu,
                    label=_("Collaboration settings"),
                    cmd=self.collab_settings)
            self.command(self.advancedmenu,
                    label=_("Disconnect from Collaboration server"),
                    cmd=self.collab_disconnect)
        elif (wanted:=getattr(self.program,'collab_wanted',None)):
            # This project WANTS collaboration and didn't get it. The old
            # menu showed the same "Connect to Collaboration server" a
            # never-connected legacy project shows, so a team member
            # working serverless all day had no way to tell (Kent
            # 2026-07-31). Name the reason, and offer the retry.
            self.command(self.advancedmenu,
                    label=_("Reconnect to Collaboration server "
                            "({why})").format(why=wanted['short']),
                    cmd=self.collab_reconnect)
            self.command(self.advancedmenu,
                    label=_("Why is collaboration off?"),
                    cmd=self.collab_why_off)
            self.command(self.advancedmenu,
                    label=_("Collaboration settings"),
                    cmd=self.collab_settings)
        else:
            self.command(self.advancedmenu,
                    label=_("Connect to Collaboration server"),
                    cmd=self.collab_connect)
            self.command(self.advancedmenu,
                    label=_("Collaboration settings"),
                    cmd=self.collab_settings)
    def collab_why_off(self):
        """Re-show the boot notice. It appears once at open; this is how
        the user gets it back after dismissing it (or after walking away
        during startup)."""
        from utilities.error_handler import notify_error
        wanted=getattr(self.program,'collab_wanted',None) or {}
        notify_error(wanted.get('message',
                        _("Collaboration is off for this session.")),
                     title=_("Collaboration is off"))
    def collab_reconnect(self):
        """Probe the server for a project that booted without it. A
        successful reconnect is a RESTART, not a hot swap — attach() must
        run before repocheck(), so the seams re-branch on the way up
        (same rule as Connect/Disconnect below)."""
        from backend.core import collab
        ok,msg=collab.retry_connection(self.program)
        log.info(f"collab reconnect: {ok} {msg}")
        self._collab_notice_maybe_restart(ok,msg)
    def collab_connect(self):
        from backend.core import collab
        ok,msg=collab.connect_current_project(self.program)
        log.info(f"collab connect: {ok} {msg}")
        self._collab_notice_maybe_restart(ok,msg)
    def collab_disconnect(self):
        from backend.core import collab
        ok,msg=collab.disconnect_current_project(self.program)
        log.info(f"collab disconnect: {ok} {msg}")
        self._collab_notice_maybe_restart(ok,msg)
    def _collab_notice_maybe_restart(self,ok,msg):
        """Success needs a restart for the seams to re-branch (the
        collab session is built once at startup), so tell the user
        and restart when they close the notice. Failure just shows
        the refusal."""
        from utilities.error_handler import notify_error
        if not ok:
            notify_error(msg,title=_("Collaboration"))
            return
        from frontend.error_notice import ErrorNotice
        ErrorNotice(msg+'\n'+_("{name} will now restart to apply "
                                "this.").format(name=self.program.name),
                    title=_("Collaboration"),
                    wait=True)
        self.program.restart()
    def collab_sync_now(self):
        # Full recorder-style routing lives in CollabSession.sync →
        # route_sync_result (config problems open the settings UI,
        # PULLED flags stale so the poll offers the reload, etc.).
        with self.parent.waiting(msg=_("Synchronizing with your team")):
            self.program.collab.sync()
    def collab_status(self):
        from utilities.error_handler import notify_error
        notify_error(self.program.collab.status_summary(),
                    title=_("Collaboration"))
    def collab_settings(self):
        from backend.core import collab
        collab.open_settings(self.program)
    def sound(self):
        self.advancedmenu.add_separator()
        options=[(_("Sound Settings"),
                self.parent.mikecheck),]
        for m in options:
            self.command(self.advancedmenu,
                    label=_(m[0]),
                    cmd=m[1]
                    )
    def record(self):
        # self.advancedmenu.add_separator() #always follows sound
        options=[(_("Number of Examples to Record"),
                self.program.ui_settings.getexamplespergrouptorecord),]
        for m in options:
            self.command(self.advancedmenu,
                    label=_(m[0]),
                    cmd=m[1]
                    )
    def sort(self):
        self.advancedmenu.add_separator()
        # While this remains broken, leave off. Is it worth fixing?
        # options=[(_("Add/Modify Ad Hoc Sorting Group"),
        #                                         self.parent.addmodadhocsort),]
        options=[]
        if getattr(self.parent,'is_sort_tone_task',False):
            options.extend([(_("Add Tone frame"), self.parent.addframe)])
        group=self.program.status.group()
        glyph=self.program.alphabet.glyph()
        if not glyph:
            glyph=_("Select")
        options.extend([(_("Resort skipped data"), self.parent.tryNAgain),
                        (_("Presort this group again"), self.parent.re_presort)])
        # Kent 2026-11-11: "current" never asks (it asked whenever the current
        # group wasn't verified); choosing a group is its own item. The group
        # is the one the label names, so the item does what it says.
        if group:
            options.append((_("Reverify current group ({group})").format(group=group),
                            lambda g=group: self.parent.reverify_group(g)))
        options.extend([(_("Reverify group (select)"),
                                    lambda: self.parent.reverify(ask=True)),
                        (_("Join Sort Groups"), self.parent.redo_join),
                        (_("Reverify Glyph (Letters; {glyph})").format(glyph=glyph),
                                                    self.parent.reverify_glyph),
                        (_("Join Glyphs (Letters)"), self.parent.redo_joinglyphs),
                        (_("Update Forms"), self.parent.manual_form_update)
                        ])
        for m in options:
            self.command(self.advancedmenu,
                    label=_(m[0]),
                    cmd=m[1]
                    )
        # advancedmenu = ui.Menu(self.menubar, tearoff=0)
        # self.menubar.add_cascade(label=_("Advanced"), menu=advancedmenu)
        # filemenu = ui.Menu(self.menubar, tearoff=0)
        # filemenu.add_command(label=_("Dictionary Morpheme"),
        #                 command=lambda x=check:Check.addmorpheme(x))
        # advancedmenu.add_command(label=_("Add Tone frame"),
        #                 command=lambda x=check:Check.addframe(x))
        # advancedmenu.add_command(label=_("Transcribe/(re)name Framed Tone Group"),
        #                         command=lambda x=check:Check.renamegroup(x))
        # advtonemenu = ui.Menu(self.menubar, tearoff=0)
        # advancedmenu.add_cascade(label=_("Tone Reports"), menu=advtonemenu)
        # advtonemenu.add_command(label=_("Name/join UF Tone Groups"),
        #                 command=lambda x=check:Check.tonegroupsjoinrename(x))
        # advtonemenu.add_command(label=_("Custom groups by sense"),
        #                         command=lambda x=check:Check.tonegroupreport(x,
        #                                                         default=False))
        # advtonemenu.add_command(label=_("Custom groups by location"),
        #                         command=lambda x=check:Check.tonegroupreport(x,
        #                                         bylocation=True, default=False))
        # advtonemenu.add_command(
        #             label=_("Custom groups by sense (comprehensive)"),
        #             command=lambda x=check:Check.tonegroupreportcomprehensive(x,
        #                                                         default=False))
        # redomenu = ui.Menu(self.menubar, tearoff=0)
        # redomenu.add_command(label=_("Previously skipped data"),
        #                         command=lambda x=check:Check.tryNAgain(x))
        # advancedmenu.add_cascade(label=_("Redo"), menu=redomenu)
        # advancedmenu.add_cascade(label=_("Add other"), menu=filemenu)
        # redomenu.add_command(
        #                 label=_("Verification of current framed group"),
        #                 command=lambda x=check:Check.reverify(x))
        # redomenu.add_command(
        #                 label=_("Digraph and Trigraph settings (Restart)"),
        #                 command=lambda x=check:Check.askaboutpolygraphs(x))
        # redomenu.add_command(
        #                 label=_("Syllable Profile Analysis (Restart)"),
        #                 command=lambda x=check:Check.reloadprofiledata(x))
        # redomenu.add_command(
        #                 label=_("Change to another Database (Restart)"),
        #                 command=lambda x=check:Check.changedatabase(x))
        # redomenu.add_command(
        #                 label=_("Verification Status file (several minutes)"),
        #                 command=lambda x=check:Check.reloadstatusdata(x))
        # advancedmenu.add_command(
        #                 label=_("Segment Interpretation Settings"),
        #                 command=lambda x=check:Check.setSdistinctions(x))
        # advancedmenu.add_command(
        #                 label=_("Add/Modify Ad Hoc Sorting Group"),
        #                 command=lambda x=check:Check.addmodadhocsort(x))
        # advancedmenu.add_command(
        #         label=_("Number of Examples to Record"),
        #         command=lambda x=check:Check.getexamplespergrouptorecord(x))
        """Unused for now"""
        # settingsmenu = ui.Menu(menubar, tearoff=0)
        # changestuffmenu.add_cascade(label=_("Settings"), menu=settingsmenu)
        """help"""
    def help(self):
        self.cascade(self,_("Help"),'helpmenu')
        helpitems=[(_("About"), self.parent.helpabout)]
        if hasattr(self.program.source_repo,'files'): #set only when repo init succeeded
            # clonetoUSB should be called if updateazt doesn't have a source (incl internet)
            helpitems+=[(_("Update {azt}").format(azt=self.program.name),
                            self.program.updateazt)]
            if 'git' in self.program.data_repo:
                helpitems+=[(_("Share data to USB"), self.program.data_repo['git'].share)]
            if self.program.source_repo.branch == 'main':
                helpitems+=[(_("Try {azt} test version").format(azt=self.program.name),
                                self.parent.trytestazt)]
            else:
                helpitems+=[(_("Revert to {azt} main version").format(azt=self.program.name),
                                self.parent.reverttomainazt)]
        # SENDING A LOG WITHOUT CRASHING FIRST. Until now the only way to
        # package a log was the error page, so a machine that merely MISBEHAVED
        # — the wrong page, a button that did nothing, a page with only Quit —
        # had no way to hand one over at all, and every field-diagnosis item on
        # the agenda stalls on exactly that. Placed after Update and
        # test/revert per Kent (2026-09-02): those are what you try first, and
        # this is what you do when they did not help.
        #
        # NOT gated on source_repo like the items above: this needs no repo, no
        # internet and no daemon, and the moment you most need it is the moment
        # something else is broken.
        helpitems+=[(_("Email log"),self.program.email_log)]
        helpitems+=[(_("What’s with the New Interface?"),
                        self.parent.helpnewinterface)
                    ]
        for m in helpitems:
            self.command(self.helpmenu,
                        label=_(m[0]),
                        cmd=m[1]
                        )
    def __init__(self, parent):
        self.parent=parent #this should always be the window where they appear
        self.program=self.parent.program
        super(Menus, self).__init__(parent)
        # if isinstance(parent,TaskDressing):
        if not parent.is_chooser:
            self.advanced()
        self.help()
        if self.program.me:
            self.command(self,self.program.filename,None)

class StatusFrame(ui.Frame):
    """This contains all the info about what the user is currently working on,
    and buttons to change it."""
    def newrow(self):
        self.irow+=1
    def setopts(self):
        self.opts={
            'row':0,
            'labelcolumn':0,
            'valuecolumn':1,
            'buttoncolumn':2,
            'labelxpad':15,
            'width':None, #10
            'columnspan':3,
            'columnplus':0}
    def proselabel(self,**kwargs):
        if not kwargs.get('parent'):
            parent=self.proseframe
            column=self.opts['labelcolumn']
            columnspan=self.opts['columnspan']
        else:
            parent=kwargs.get('parent')
            column=parent.ncolumns() #just do the next in this line
            columnspan=1
        ipadx=0
        text=kwargs.get('text',kwargs.get('label'))
        if not self.mainrelief:
            l=ui.Label(parent, text=text,font='report',anchor='w')
        else:
            l=ui.Button(parent,text=text,font='report',anchor='w',
                relief=self.mainrelief)
        # A GAP BETWEEN WORDS THAT ARE SEPARATE WIDGETS. These labels are
        # gridded side by side to make one sentence — "Looking at {profile}"
        # then "{ps} words ({count})" — and with nothing between them the
        # page read "Looking at CVCVNoun words (51)". The space cannot go
        # in either string: each is a translatable sentence fragment, and a
        # leading or trailing space in a catalogue entry is invisible to a
        # translator and routinely lost (the same reason yesterday's field
        # quotes became their own widgets rather than parts of the
        # neighbouring text).
        #   So it is padding, on every label after the first in a line. The
        # first gets none, or the sentence would start indented.
        padx=(0 if column == 0 else 4)
        l.grid(column=column, row=self.irow, columnspan=columnspan,
                ipadx=ipadx, padx=padx, sticky='w')
        if kwargs.get('cmd'):
            l.bind('<ButtonRelease-1>',kwargs.get('cmd'))
        if kwargs.get('tt'):
            ttl=ui.ToolTip(l,kwargs.get('tt'))
        return l

    def prosefield(self, key, prefix, var, options_fn, setter, tt,
                   parent=None, editable=False, value_fn=None, suffix=None,
                   prefix_fn=None, allow_new=False, delimit=None,
                   placeholder=None):
        """A prose line whose LAST WORD is the setting, changed in place.

        "Studying Kent's English" is a sentence with a value in it, and
        clicking it used to raise a window — one per language question, five
        of them, each a title bar and a list wrapped around a single choice
        (the settings-prompts-in-one-window item). The sentence now ends in a
        click-to-edit value: the chooser opens where the word is.

        NO RESERVED WIDTH and the prefix anchored WEST, unlike the settings
        page. These are sentences, not a column of names — "Using" must sit
        against the language it names — and the status frame is left-aligned,
        so a chooser wider than the word it replaces grows rightward into
        empty space instead of shifting anything.

        `options_fn` returns the app's own `{'code','name'}` dicts, so the
        user picks a NAME and the setter is given the CODE it belongs to —
        the same split `_option_dialog` made, without the window.
        """
        # A FRAME OF ITS OWN PER PAIR — the opposite of the settings page,
        # and for the opposite reason. There, names and values share the
        # parent's columns so they line up ACROSS rows. Here they must not:
        # the prose lines sit in the same grid as "Using second form field
        # ‘Plural’ (Noun)" and "Parse with confirmation at Two fields, which
        # don't parse", so a shared column 0 is as wide as the longest of
        # those and "Using" ended up an inch from the language it names
        # (Kent, 2026-09-15: "excess spacing"). Inside its own frame a pair
        # is measured only against itself, and the words sit together.
        holder = ui.Frame(parent if parent is not None else self.proseframe,
                          row=self.irow,
                          column=(parent.ncolumns() if parent is not None
                                  else self.opts['labelcolumn']),
                          sticky='w')
        # A PREFIX THAT CAN GO AWAY. Most are fixed words, but the second
        # gloss language's is not: with a second language the line reads
        # "… and French", and with none it reads "… only" — not "and only"
        # (Kent, 2026-09-16). So the prefix is a variable when the caller
        # gives a `prefix_fn`, re-read whenever the value is, and the label
        # tracks it the way any other Variable-backed label does.
        prefix_var = None
        if prefix_fn is not None:
            prefix_var = ui.StringVar(value=prefix_fn())
            prefix = prefix_var
        field = composites.choice_field(
                    holder, var,
                    lambda: [o['name'] for o in options_fn()],
                    editable=editable,
                    label=prefix,
                    label_anchor='w',
                    # NO RESERVED WIDTH. That is the settings page's device
                    # for stopping a column resizing when a chooser opens;
                    # here it would put 25 characters of nothing between
                    # "Using" and the language it names. A prose line is
                    # left-aligned in a frame of its own, so a chooser wider
                    # than the word it replaces grows rightward into empty
                    # space and shifts nothing.
                    width=None,
                    delimit=delimit,
                    # A WORD THE LABEL MAY SAY AND THE EDITOR MAY NOT —
                    # `<unset>` on the second-form field line. See
                    # `ClickToEdit.showing_placeholder`.
                    placeholder=placeholder,
                    font='report',
                    on_commit=lambda chosen: self._setlang(
                                    chosen, options_fn, setter, value_fn,
                                    var, allow_new, prefix_fn, prefix_var),
                    row=0, column=0)
        # A TRAILING WORD, for the lines that have one: "Using second form
        # field ‘Plural’ (Noun)" is prefix, value, suffix, and the part that
        # says WHICH grammatical category has to stay on screen while the
        # value is being chosen — it is what tells the two field lines apart.
        if suffix:
            # `endcolumn`, not a literal: the field's own width in columns
            # varies with whether it has a name and delimiters, and counting
            # it here would go wrong the moment either changed.
            ui.Label(holder, text=suffix, font='report', anchor='w',
                     row=0, column=getattr(field, 'endcolumn', 2),
                     sticky='w')
        for w in (field.namelabel, field.shown):
            if w is not None:
                ui.ToolTip(w, tt)
        self.labels[key] = {'text': var, 'field': field,
                            'prefix': prefix_var}
        return field

    # ── Prose SENTENCES: one translated string, values clicked in place ──
    # WHY (Kent, 2026-10-19): converting these lines from dialogs to
    # click-to-edit values split each sentence into fragments — "Using",
    # "Meanings in", "and", "words ({count})" — that a translator sees with
    # no idea what follows and no way to move the value, while the whole
    # sentences ("Using {lang}") sat translated in the catalog, unused. Now
    # each line is ONE msgid with a named slot per clickable value; it is cut
    # at the slots in whatever ORDER the translation puts them, and the
    # fields are made in that order.
    #   Punctuation touching a slot — the comma after "Checking Vowels", the
    # quotes round a field name — becomes that field's delimiter, so it
    # renders tight against the value (a separate label sits in its own
    # padded cell: "Vowels ,").
    _CLOSING_PUNCT = ',;:.!?)]’”»、，。：；！？）'
    _OPENING_PUNCT = '‘“«([（'
    _SLOT = re.compile(r'\{(\w+)\}')

    def _sentence_parts(self, template, slots, fmt=None):
        """Cut `template` at the named `slots`.

        Returns (order, texts, delims): the slots in the template's order;
        texts[0] before the first slot … texts[-1] after the last (other
        placeholders filled from `fmt`, delimiter punctuation removed); and
        delims[slot] = (opening, closing) punctuation that touches it."""
        fmt = fmt or {}
        order, texts, last = [], [], 0
        for m in self._SLOT.finditer(template):
            if m.group(1) in slots:
                texts.append(template[last:m.start()])
                order.append(m.group(1))
                last = m.end()
        texts.append(template[last:])

        def fill(t):
            def one(m):
                v = fmt.get(m.group(1))
                return m.group(0) if v is None else str(v)
            return self._SLOT.sub(one, t)
        texts = [fill(t) for t in texts]
        delims = {s: ['', ''] for s in order}
        for i, s in enumerate(order):
            before, after = texts[i], texts[i + 1]
            while before and before[-1] in self._OPENING_PUNCT:
                delims[s][0] = before[-1] + delims[s][0]
                before = before[:-1]
            while after and after[0] in self._CLOSING_PUNCT:
                delims[s][1] += after[0]
                after = after[1:]
            texts[i], texts[i + 1] = before, after
        return order, [t.strip() for t in texts], \
            {s: tuple(d) for s, d in delims.items()}

    def prose_sentence(self, key, template, fields, parent=None,
                       template_fn=None, fmt_fn=None):
        """A prose line from ONE translated `template`, with a clickable
        field per `{slot}`.

        `fields` maps each slot name to `prosefield` keyword arguments
        (`key`, `var`, `options_fn`, `setter`, `tt`, plus any of
        `prosefield`'s optional ones). Slots absent from the template are
        not drawn. `template_fn`, if given, is re-read whenever a value
        changes (e.g. "… and {lang2}" vs "… {lang2}"), and `fmt_fn` supplies
        the other placeholders (e.g. {count}); both refresh the text between
        the fields. Its slot ORDER is fixed when the line is built."""
        tmpl = template_fn() if template_fn else template
        fmt = fmt_fn() if fmt_fn else {}
        order, texts, delims = self._sentence_parts(tmpl, set(fields), fmt)
        dynamic = template_fn is not None or fmt_fn is not None
        if parent is None and len(order) > 1:
            parent = ui.Frame(self.proseframe, row=self.irow, column=0,
                              columnspan=3, sticky='w')
        textvars = []

        def text_for(t):
            if dynamic:
                v = ui.StringVar(value=t)
                textvars.append(v)
                return v
            textvars.append(None)
            return t or None
        for i, slot in enumerate(order):
            kw = dict(fields[slot])
            kw.setdefault('delimit', delims[slot]
                          if any(delims[slot]) else None)
            prefix = text_for(texts[i])
            suffix = text_for(texts[-1]) if i == len(order) - 1 else None
            self.prosefield(kw.pop('key'), prefix, kw.pop('var'),
                            kw.pop('options_fn'), kw.pop('setter'),
                            kw.pop('tt'), parent=parent, suffix=suffix, **kw)
        if dynamic:
            self.sentences[key] = {'template': template,
                                   'template_fn': template_fn,
                                   'fmt_fn': fmt_fn, 'slots': set(fields),
                                   'order': order, 'vars': textvars}
        return parent

    def refresh_sentences(self):
        """Re-read every dynamic sentence's template and placeholders, and
        reset the text between its fields."""
        for key, s in list(getattr(self, 'sentences', {}).items()):
            try:
                tmpl = s['template_fn']() if s['template_fn'] else \
                    s['template']
                fmt = s['fmt_fn']() if s['fmt_fn'] else {}
                order, texts, _d = self._sentence_parts(tmpl, s['slots'],
                                                        fmt)
                if order != s['order']:
                    log.info("sentence %s: the translation orders its "
                             "values %s here but %s when built; keeping "
                             "the built order", key, order, s['order'])
                # prefixes in order, then the suffix after the last field
                for var, text in zip(s['vars'], texts[:len(order)]
                                     + texts[-1:]):
                    if var is not None:
                        var.set(text)
            except Exception as e:
                log.info("couldn't refresh sentence %s (%r)", key, e)

    def _setlang(self, chosen, options_fn, setter, value_fn=None, var=None,
                 allow_new=False, prefix_fn=None, prefix_var=None):
        """Map the name the user picked back to the code the setter wants,
        then show what the setting ACTUALLY became.

        The two are not always the same word, and the second gloss language
        is the case that proves it: picking "just use Kent's English" means
        NO second language, so the line should read "and only" — but the
        field was left showing the option's own label, because nothing
        re-read the setting after the setter ran (Kent, 2026-09-15:
        "glosslang2 behavior not consistent (should say 'only' if 'just
        use ...' selected)").
        """
        for opt in options_fn():
            if str(opt['name']) == str(chosen):
                setter(opt['code'])
                break
        else:
            # `allow_new`, NOT `editable` — TYPING AND INVENTING ARE TWO
            # DIFFERENT PERMISSIONS, and the sense picker needs the first
            # without the second. It is editable so you can SEARCH 1700
            # senses by typing, but its codes are sense OBJECTS: a typed
            # string that matches nothing is a search that found nothing, not
            # a new sense, and handing it to the setter would store a string
            # where a sense belongs.
            #   The second form field is the opposite: its code IS the name,
            # so a name the database has never seen is a perfectly good
            # answer (it used to take a third window to give one).
            if allow_new and str(chosen).strip():
                setter(str(chosen))
            else:
                log.info("%r is not one of the options offered; leaving it "
                         "alone", chosen)
        if value_fn is not None and var is not None:
            try:
                var.set(value_fn())
            except Exception as e:
                log.info("couldn't re-read the language setting (%r)", e)
        if prefix_fn is not None and prefix_var is not None:
            try:
                prefix_var.set(prefix_fn())
            except Exception as e:
                log.info("couldn't re-read the line's prefix (%r)", e)
        # The words between the fields may depend on what was just chosen
        # ("… and French" vs "… only").
        self.refresh_sentences()
    def button(self,text,fn,**kwargs): #=opts['labelcolumn']
        """cmd overrides the standard button command system."""
        ttt=kwargs.pop('tttext',None)
        b=ui.Button(self.proseframe, choice=text, text=text, anchor='c',
                        cmd=fn, width=self.opts['width'],
                        column=0, row=self.irow,
                        columnspan=self.opts['columnspan'],
                        wraplength=int(self.program.tk_root.wraplength/4),
                        **kwargs)
        if ttt:
            tt=ui.ToolTip(b,ttt)
        return b
    """These functions point to self.program.taskchooser functions, betcause we don't
    know who this frame's parent is"""
    def makeproseframe(self):
        if hasattr(self,'proseframe'):
            self.proseframe.destroy()
        self.proseframe=ui.Frame(self,row=0,column=0,sticky='nw')
    # ── The language lines: the value is what you click ──────────────────
    # Each of these was a sentence bound to a handler that raised a WINDOW —
    # five windows for five language questions, each a title bar and a list
    # around one choice. The sentence now ends in a click-to-edit value, so
    # the chooser opens where the word is
    # (the settings-prompts-in-one-window item, 2026-09-15).
    #   `…value()` is the part that is editable; the sentence around it is
    # one translated template, cut by `prose_sentence`. (The `…label()`
    # methods that built the old whole-line text had no callers left and
    # were removed 2026-10-19; their sentences live on as the templates.)
    def interfacelangvalue(self):
        return str(self.program.settings.languagenames[
                                        self.program.interfacelang()])

    def interfacelangoptions(self):
        return [{'code': i,
                 'name': self.program.settings.languagenames[i]}
                for i in self.program.interfacelangs]

    def updateinterfacelang(self):
        if 'interfacelang' not in self.labels:
            return
        self.labels['interfacelang']['text'].set(self.interfacelangvalue())
    def interfacelangline(self):
        self.prose_sentence('interfacelang', _("Using {lang}"), {
            'lang': dict(key='interfacelang',
                         var=self.program.settings.get_ui_var(
                             'interfacelang_label', self.interfacelangvalue()),
                         options_fn=self.interfacelangoptions,
                         setter=self.program.settings.interfacelangwrapper,
                         tt=_("change the interface language"),
                         value_fn=self.interfacelangvalue)})
    def analangvalue(self):
        return str(self.program.settings.languagenames[
                                        self.program.params.analang()])

    def analangoptions(self):
        return [{'code': lang,
                 'name': self.program.settings.languagenames[lang]}
                for lang in (self.program.db.analangs or [])]

    def updateanalang(self):
        if 'analangline' not in self.labels:
            return
        self.labels['analangline']['text'].set(self.analangvalue())
    def analangline(self):
        self.newrow()
        var=self.program.settings.get_ui_var('analang_label',
                                             self.analangvalue())
        # ONE LINE, TWO KINDS, decided by the DATA. With two or more analysis
        # languages in the file this is a choice between them; with one there
        # is nothing to choose, and what the user wants is to NAME it — which
        # is what `getanalang` did by redirecting to `getanalangname`
        # (ui_shell.py:3837, "The user probably wants to change display").
        # The old line picked its handler by whether the language had a name,
        # and then that handler picked again by the count, so the name test
        # only ever decided the tooltip.
        template=_("Studying {lang}")
        if len(self.program.db.analangs or []) > 1:
            self.prose_sentence('analangline', template, {
                'lang': dict(key='analangline', var=var,
                             options_fn=self.analangoptions,
                             setter=self.program.settings.setanalang,
                             tt=_("Change analysis language"),
                             value_fn=self.analangvalue)})
        else:
            # ITS OWN FRAME, like `prosefield`'s — straight into `proseframe`
            # it shared columns with "Using second form field ‘Plural’
            # (Noun)" and sat an inch from its own value (Kent, 2026-09-15:
            # the "Studying" line was the one still spaced out after the
            # others came right).
            holder=ui.Frame(self.proseframe, row=self.irow,
                            column=self.opts['labelcolumn'], sticky='w')
            # The same sentence as the chooser line, cut at {lang}; an entry
            # field takes only a label before it, so text a translation puts
            # AFTER the name follows as a plain label.
            _order,texts,_d=self._sentence_parts(template,{'lang'})
            self.labels['analangline']={'text':var,
                    'field':composites.entry_field(
                        holder, var,
                        label=texts[0] or None, label_anchor='w',
                        font='report',
                        on_commit=self.program.ui_settings.setanalangname,
                        row=0, column=0)}
            if texts[-1]:
                ui.Label(holder, text=texts[-1], font='report', anchor='w',
                         row=0, column=getattr(
                             self.labels['analangline']['field'],
                             'endcolumn', 2), sticky='w')
            ui.ToolTip(self.labels['analangline']['field'].shown,
                       _("Set analysis language Name"))
    def glosslangvalue(self):
        return str(self.program.settings.languagenames[
                                self.program.settings.glosslangs.lang1()])

    def glosslangvalue2(self):
        if len(self.program.settings.glosslangs) > 1:
            return str(self.program.settings.languagenames[
                                self.program.settings.glosslangs.lang2()])
        return _("only")

    def glosslangtemplate(self):
        """The whole gloss-language sentence, for the current settings.

        "and" only when there IS a second language: with none the line reads
        "Meanings in X only", not "and only" (Kent, 2026-09-16) — the word
        "only" does the joining itself, and it is the clickable {lang2}."""
        if len(self.program.settings.glosslangs) > 1:
            return _("Meanings in {lang} and {lang2}")
        # Translators: {lang2} shows the word "only" (clicking it adds a
        # second gloss language), e.g. "Meanings in French only".
        return _("Meanings in {lang} {lang2}")

    def _glosslang_choices(self):
        """Every gloss language on offer, in a STABLE order: the database's,
        then any chosen one it lacks. Was a set, so the menus reordered
        from run to run."""
        return list(dict.fromkeys(list(self.program.db.glosslangs or [])
                                  +list(self.program.settings.glosslangs)))
    def _glosslang_option(self,lang,switch=False):
        # " (switch)" marks the choice that SWAPS the two languages rather
        # than replacing one (Kent, 2026-10-19: "just so we're clear").
        name=self.program.settings.languagenames[lang]
        if switch:
            name=_("{language} (switch)").format(language=name)
        return {'code': lang, 'name': name}

    def glosslangoptions(self):
        gl=self.program.settings.glosslangs
        second=gl[1] if len(gl) > 1 else None
        return [self._glosslang_option(lang,switch=lang == second)
                for lang in self._glosslang_choices()]

    def glosslangoptions2(self):
        gl=self.program.settings.glosslangs
        first=gl[0] if gl else None
        # The first language is offered here only when there IS a second to
        # swap it with; with none, choosing it would mean nothing.
        langs=[self._glosslang_option(lang,switch=lang == first)
               for lang in self._glosslang_choices()
               if lang != first or len(gl) > 1]
        # "just use X" is how you say NO SECOND LANGUAGE — it has to be on
        # the list, because a list you cannot decline is one you cannot undo.
        langs.append({'code': None,
                      'name': _('just use {name}').format(
                          name=self.program.settings.languagenames[
                              self.program.settings.glosslangs.lang1()])})
        return langs

    def updateglosslangs(self):
        if 'glosslang' not in self.labels:
            return
        self.labels['glosslang']['text'].set(self.glosslangvalue())
        self.labels['glosslang2']['text'].set(self.glosslangvalue2())
        self.refresh_sentences()
    def glosslangline(self):
        self.newrow()
        # BOTH GLOSS LANGUAGES ON ONE LINE, as before: "Meanings in X and Y",
        # now from one translated sentence (see `prose_sentence`).
        self.prose_sentence('glosslang', None, {
            'lang': dict(key='glosslang',
                         var=self.program.settings.get_ui_var(
                             'glosslang_label', self.glosslangvalue()),
                         options_fn=self.glosslangoptions,
                         setter=self.program.settings.setglosslang,
                         tt=_("change this gloss language")
                            if len(self.program.settings.glosslangs) > 1
                            else _("change this glosslang"),
                         value_fn=self.glosslangvalue),
            'lang2': dict(key='glosslang2',
                          var=self.program.settings.get_ui_var(
                              'glosslang2_label', self.glosslangvalue2()),
                          options_fn=self.glosslangoptions2,
                          setter=self.program.settings.setglosslang2,
                          tt=_("add another gloss language"),
                          value_fn=self.glosslangvalue2)},
            template_fn=self.glosslangtemplate)
    def updatefields(self):
        for ps in [self.program.settings.nominalps, self.program.settings.verbalps]:
            # unset (None) on a lexicon with no POS yet, e.g. the text-word
            # lexicon (Kent, 2026-11-21): it has no fields label either
            if ps and 'fields'+ps in self.labels:
                self.labels['fields'+ps]['text'].set(self.fieldsvalue(ps))
    def fieldslabel(self,ps):
        return (_("Using second form field ‘{field}’ ({ps})").format(
                    field=self.fieldsvalue(ps), ps=ps))

    def fieldsvalue(self,ps):
        # ONE SENTINEL, OWNED BY THE LAYER THAT REFUSES IT. This returned a
        # literal `'<unset>'` while `settings` knew nothing about the
        # string, so the setter had no way to tell a placeholder from an
        # answer — and one duly reached `project.json` (Kent, 2026-09-17).
        # `secondformfieldset` is the same test every other consumer uses.
        if self.program.settings.secondformfieldset(ps):
            return str(self.program.settings.secondformfield[ps])
        return self.program.settings.UNSETFIELD

    def fieldsoptions(self,ps):
        """The field names already in the database, plus the defaults.

        `code` and `name` are the same thing here — the setting IS the field
        name — but the shape matches the language lines so `_setlang` can map
        either kind back for the setter.

        `othername` is excluded: the other grammatical category's field
        cannot also be this one's. The dialog this replaced took the same
        precaution, by an argument of that name."""
        s=self.program.settings
        if ps == s.nominalps:
            opts, othername = s.plopts, s.imperativename
        else:
            opts, othername = s.impopts, s.pluralname
        names=[]
        for name in list(opts or []):
            if name and name != othername and name not in names:
                names.append(name)
        return [{'code':n,'name':n} for n in names]
    def updatewordcheck(self):
        if 'wordcheck' not in self.labels:
            return
        self.labels['wordcheck']['text'].set(self.wordcheckvalue())

    def wordcheckvalue(self):
        return self.program.params.word_check_name()

    def wordcheckoptions(self):
        """The word checks, shaped for `_setlang`'s code/name mapping.

        Unlike `fieldsoptions` the code and the name are DIFFERENT here: the
        user picks "‘Plural’ forms (Noun)" and the setter is given `pl`."""
        return [{'code':code,'name':name}
                for code, name in self.program.params.word_checks()]

    def wordcheckline(self):
        """WHICH FORM OF THE WORD this task works on — a word check.

        NOT the cvt check line (`cvcheck`, further down), which picks
        segments WITHIN a form: the first vowel, the tone frame. Kent,
        2026-09-29: "these are **word** checks, not cvt checks." The two are
        independent — you sort the first vowel OF the citation form — and
        this page never draws the cvt line anyway (`WordCollection` sets
        `do_not_show_slices`, so `makeui` skips the whole slice block).

        This replaces a CLASS PER FORM. `WordCollectionLexeme`,
        `WordCollectionCitation`, `WordCollectionPlural` and
        `WordCollectionImperative` each existed to hard-code one ftype, and
        the chooser offered none of them. Kent, 2026-09-29: "can we
        generalize [the one live collection task] to include a check line
        that would allow users to select between lx, lc, pl, and imp? I think
        that was the original intent." Plan 2 of
        the second-form flags audit.

        NOT EDITABLE, unlike the field line below it. A field name the
        database has never seen is a fine answer; a form code it has never
        heard of is not — there are exactly four, and two of them exist only
        when their field is named.

        ONLY WHERE NOTHING ELSE ALREADY CHOOSES THE FORM — which is why
        `whole_word_checks` is not the test. All three word-check pages
        carry that flag and only one wants this line:

        * **word collection** — no cvt line at all (`do_not_show_slices`),
          so this is the only place to pick a form. Draws it.
        * **the syllable sort** — its CHECK LINE is the form chooser as of
          plan 6: `checks()` for cvt 'S' lists the word checks and
          `setcheck` sets the ftype from the one picked. A second control
          for the same setting would be two ways to say one thing.
        * **the record page** — shows a record button per form it finds, so
          there is nothing to choose first. Kent, 2026-09-29: "IF we're
          presenting to record ALL word forms in an entry, then there is no
          real point to displaying or offering a choice."

        The flag says which. Acting on a change is a separate contract,
        `reload_for_word_check`.
        """
        if not getattr(self.program.task,'offers_word_check_line',False):
            log.info("no word-check line for %s: a word-check page, but not "
                     "one that needs its own chooser",
                     type(self.program.task).__name__)
            return
        self.newrow()
        # The task's own sentence ("Collecting {form} forms"): `word_checks`
        # names are adjectival, so the line reads "Collecting Citation
        # forms" and the slice line "Looking at Citation C1C words" off the
        # same list.
        self.prose_sentence('wordcheck',
                            _(getattr(self.program.task,'word_check_sentence',
                                      "Working on {form} forms")),
                            {'form': dict(
                                key='wordcheck',
                                var=self.program.settings.get_ui_var(
                                    'wordcheck_label', self.wordcheckvalue()),
                                options_fn=self.wordcheckoptions,
                                setter=self.program.settings.setwordcheck,
                                tt=_("change which form of the word you are "
                                     "working on"),
                                value_fn=self.wordcheckvalue)})

    def fieldsline(self):
        # log.info("Starting fieldsline w/self {} ({})".format(self,type(self)))
        # log.info("Starting fieldsline w/task {} ({})".format(self.task,
        #                                                     type(self.task)))
        for ps in [self.program.settings.nominalps, self.program.settings.verbalps]:
            if not ps:
                continue
            self.newrow()
            # THE ASSURANCE MOVED OUT OF HERE. This used to call the chooser
            # dialog to define an unset field, which made the guarantee a
            # SIDE EFFECT OF RENDERING: a task that needed the setting but
            # did not draw this line never got it, and a page that drew the
            # line raised a dialog while the user was still reading it.
            # Kent, 2026-09-17: "assuring second forms are there before
            # using them is good, but maybe that should be on runcheck(),
            # rather than displaying settings (given that settings display
            # can be all kinds of wonky before finally settling on the
            # values to use, before using them)."
            #   It is `Sort.runcheck` that now asks, once, at the point of
            # use — see `assure_second_forms`.
            # EDITABLE, because the answer may not be on the list. The old
            # flow was three windows deep for this one value — pick from the
            # database's fields, or "other" for the defaults, or "custom" to
            # type a name — three windows deep, and deleted 2026-09-29.
            # An editable combo is all three: the existing names are offered,
            # and anything else can be typed. Kent, 2026-09-15: "second forms
            # combo/entry".
            # ONE WHOLE SENTENCE, the quotes in it. `prose_sentence` turns
            # the quotes that touch {field} into the field's delimiters, so
            # they still render tight ("‘Plural’", not "‘ Plural ’") while
            # the translator sees the whole phrase — not one ending in a
            # lone ‘ (Kent, 2026-09-16), and not three fragments either.
            self.prose_sentence('fields'+ps,
                _("Using second form field ‘{field}’ ({ps})"),
                {'field': dict(
                    key='fields'+ps,
                    var=self.program.settings.get_ui_var(
                        'fields'+ps+'_label', self.fieldsvalue(ps)),
                    options_fn=lambda ps=ps: self.fieldsoptions(ps),
                    setter=(self.program.settings.setsecondformfieldN
                            if ps == self.program.settings.nominalps
                            else self.program.settings.setsecondformfieldV),
                    tt=_("change this field"),
                    editable=True, allow_new=True,
                    value_fn=lambda ps=ps: self.fieldsvalue(ps),
                    # SHOWN, NEVER OFFERED. `fieldsvalue` says `<unset>`
                    # when no field is defined; the combo opened with that
                    # word in it as though it were the current field name,
                    # and committing it is how the string reached
                    # `project.json` (Kent, 2026-09-17: "we don't want that
                    # value to show in the editor at all").
                    placeholder=self.program.settings.UNSETFIELD)},
                fmt_fn=lambda ps=ps: {'ps': ps})
    def assure_second_forms(self, then=None):
        """Every second-form field defined? If not, open the first one.

        ASKED AT THE POINT OF USE, not while settings are being drawn.
        `fieldsline` used to define an unset field as a side effect of
        rendering itself, which meant the guarantee depended on the line
        being drawn and arrived while the user was still reading the page.
        Kent, 2026-09-17: settings display "can be all kinds of wonky before
        finally settling on the values to use, before using them."

        AN EDIT IN PLACE, NOT A MODAL. The old path raised a chooser window
        per field, and is gone (2026-09-29). Kent: "in the current paradigm,
        it would make more sense for [the chooser] to simply mark the
        appropriate settings label as 'edit', rather than keeping the old
        dialog just for this." The
        cost he named is real — two undefined fields means two passes — and
        `then` is what stops those being two CLICKS: committing the field
        re-enters the work, so the user makes one gesture per missing value
        and the sort starts when the last one lands.

        `<unset>` is a DISPLAY string (`fieldsvalue`), never a stored value,
        so the test is membership in the settings dict, not the text shown.

        Returns True when nothing was missing and the caller may proceed."""
        # `secondformfieldset`, NOT membership. A stored `<unset>` is a
        # placeholder that reached `project.json`, and testing presence read
        # it as an answer — so this would never have prompted for a field
        # that was never set. See `SettingsManager.UNSETFIELD`.
        missing=[ps for ps in (self.program.settings.nominalps,
                               self.program.settings.verbalps)
                 if ps and not self.program.settings.secondformfieldset(ps)]
        if not missing:
            return True
        ps=missing[0]
        field=(self.labels.get('fields'+ps) or {}).get('field')
        if field is None or not hasattr(field,'edit'):
            # No field on this page to open — the line is not drawn here.
            # Say so and let the caller proceed rather than blocking work on
            # a widget that does not exist.
            log.info("second form field for %s is undefined and this page "
                     "has no field to open; continuing without it",ps)
            return True
        log.info("second form field for %s is undefined; opening it rather "
                 "than raising a dialog",ps)
        if then is not None:
            # ONLY IF WE OPENED IT, AND ONLY IF A VALUE ARRIVED. Kent,
            # 2026-09-17, on the resume: "ONLY ONLY ONLY if it got there
            # from runcheck. NEVER runcheck just because that was set."
            #
            # Three guards, because `commit` fires on more than a
            # deliberate answer:
            #   * the hook exists ONLY on a field this method opened, so
            #     editing the same field by hand never carries it;
            #   * it is cleared FIRST, so it can fire at most once and a
            #     later edit cannot resurrect it;
            #   * and it checks the setting is now actually DEFINED —
            #     `close_open_field` commits our field when the user clicks
            #     a different one, so a commit is not proof that the value
            #     was supplied. Without this, walking away from the field
            #     would start a sort nobody asked for, which is exactly the
            #     case being forbidden.
            def resume(*args,**kwargs):
                field.after_commit=None
                # `secondformfieldset`, NOT membership: a stored `<unset>`
                # is present and still means nothing is defined.
                if not self.program.settings.secondformfieldset(ps):
                    log.info("second form field for %s still undefined "
                             "after the field closed; NOT resuming",ps)
                    return
                try:
                    then()
                except Exception as e:
                    log.info("could not resume after defining the second "
                             "form field for %s: %r",ps,e)
            field.after_commit=resume
        field.edit()
        return False

    def updateprofile(self):
        if 'profile' not in self.labels:
            return
        # VALUES, not sentences: "Looking at" and "words (N)" are their own
        # widgets now (see `sliceline`), so these set only the part the
        # fields show. Delegating the ps half to `updateps` keeps the word
        # count in one place rather than two.
        self.labels['profile']['text'].set(self.profilevalue())
        self.updateps()
    def updateps(self):
        if 'ps' not in self.labels:
            return
        # The field shows the category; the word count is in the sentence's
        # text after it ("… {ps} words ({count})"), refreshed here.
        self.labels['ps']['text'].set(self.psvalue())
        self.refresh_sentences()
        self.makesliceattrs()
    def profilevalue(self):
        """The syllable profile alone — the part the field edits.

        A click-to-edit field needs the VALUE by itself; the sentence round
        it ("Looking at {profile} …") is the slice line's template."""
        if self.program.params.cvt()=='σ':
            # THE PROFILE CLASS, which is what 'S' slices by — `C2V`, not a
            # cvprofile. This returned '' with the note "'S' sorts the whole
            # ps across profiles; there is no single profile to show", which
            # was wrong twice: the slice IS a single profile class once the
            # three primitives compose one (`status.node(cvt='σ', …,
            # profile=profile_class, …)` has always keyed on it), and there
            # is no ps in it at all.
            #   Before that, during prep, there genuinely is no class yet —
            # `SYLLABLE_SLICE_SENTINEL` stands in — and the honest word for
            # the slice then is every word in the file. Every word, not
            # every word of one category: see the
            # syllable-sort-is-not-per-ps item.
            profile=self.program.slices.profile()
            if not profile or profile==self.program.params.SYLLABLE_SLICE_SENTINEL:
                return _("all words")
            return str(profile)
        return self.program.slices.profile() or _("<no syllable profile>")

    def profileoptions(self):
        """Profiles for the current ps, each with its word count.

        THE COUNT IS PART OF THE NAME, as it was in the window this
        replaces (`ui_settings.getprofile` built `f"{x} ({count})"` for its
        list box): choosing a profile with no words in it is a mistake the
        count prevents. `code` is the bare profile, which is what the setter
        takes.

        Empty when there is no ps — the old window raised an ErrorNotice for
        that, which is the wrong shape for a field that opens in place; an
        empty list simply offers nothing to pick."""
        ps=self.program.slices.ps()
        if not ps:
            return []
        counts={}
        try:
            counts.update(self.program.slices.valid() or {})
            adhoccounts=self.program.slices.adhoccounts()
            if adhoccounts:
                counts.update(adhoccounts)
        except Exception as e:
            log.info("no profile counts to offer: %s",e)
        profiles=list(self.program.status.profiles())
        try:
            adhoc=self.program.slices.adhoc()
            if ps in adhoc:
                profiles+=[p for p in adhoc[ps] if p not in profiles]
        except Exception as e:
            log.info("no ad hoc profiles to offer: %s",e)
        allps=(self._all_ps_applies()
               and getattr(self.program,'sorting_all_ps',False))
        pss=[ps]
        if allps: # every category's profiles, counts summed (Kent 2026-12-02)
            pss=list(getattr(self.program.slices,'_profiles',{}) or [ps])
            for _ps in pss:
                profiles+=[p for p in self.program.slices.profiles(_ps)
                           if p not in profiles]
        out=[]
        for p in dict.fromkeys(profiles):
            ns=[counts.get((p,_ps)) for _ps in pss]
            ns=[n for n in ns if n is not None]
            n=sum(ns) if ns else None
            out.append({'code':p,
                        'name':f"{p} ({n})" if n is not None else str(p)})
        return out

    def _all_ps_applies(self):
        """'All' (every category pooled) exists for segmental sorting only:
        tone frames are category-bound, and syllable sorting has no ps."""
        return self.program.params.cvt() in ('C','V')

    def psvalue(self):
        if (self._all_ps_applies()
                and getattr(self.program,'sorting_all_ps',False)):
            # "Looking at … all words" (Kent 2026-12-02: "just 'all' works better
            # in the prose")
            # TRANSLATORS: in "Looking at <profile> all words": every grammatical category
            return _("all")
        return self.program.slices.ps() or _("<no grammatical category>")

    def psoptions(self):
        """Lexical categories, as the old `getps` window offered them — and, for
        C/V sorting, "All" (Kent 2026-12-02: "There is NO 'All' in that list";
        it had been added only to the old getps dialog, not this chooser)."""
        pss=list(self.program.db.pss)
        extra=getattr(self.program.settings,'additionalps',None)
        if extra:
            pss+=[p for p in extra if p not in pss]
        out=[{'code':p,'name':p} for p in pss]
        if self._all_ps_applies(): # first in the list (Kent 2026-12-02)
            out.insert(0,{'code':self.program.settings.ALL_PS,
                          'name':_("All grammatical categories")})
        return out

    def sliceline(self):
        # TWO FIELDS, ONE SENTENCE. Both `prosefield`s share this frame so
        # they sit side by side — "Looking at CVCV" + "Noun words (51)" —
        # rather than each making its own row. Converted from two clickable
        # labels, each of which raised a window: the profile one built its
        # own list box with counts (`ui_settings.getprofile`), the category
        # one an `_option_dialog`. See
        # the settings-prompts-in-one-window item.
        self.newrow()
        line=ui.Frame(self.proseframe,row=self.irow,column=0,
                        columnspan=3,sticky='w')
        # NO ps ON THE SYLLABLE SORT. A cvprofile and its profile class are
        # facts about the FORM, so nothing on that page varies by category —
        # Kent, 2026-09-30: "NOTHING in SortSyllables does", and "we
        # shouldn't be sorting by syllable profile for each ps". The slice
        # there is the profile class alone ("Looking at C2V words"), or
        # every word in the file while the three primitives are still being
        # established. See the syllable-sort-is-not-per-ps item.
        #   `profilevalue` carries that: the profile class, or "all words"
        # for the prep sentinel. It used to return '' here, which drew a
        # prefix with nothing after it and a chooser offering profiles that
        # did not apply (Kent: "'looking at {ps} words' has the editor for
        # primitives when clicking on 'looking', but no label?") — and it
        # LEAKED onto Record Words, which draws this line with whatever cvt
        # it inherited.
        syllables=self.program.params.cvt()=='σ'
        # THE FORM COMES FIRST, because it is the widest scope on the line.
        # Kent, 2026-09-30: "looking at {ps} words is the higher scope (than
        # checking {cvt}, working on {check}) and {ftype} is higher than ps,
        # or at least on the same level … I think putting ftype before ps
        # might be generalizable." So the line reads outside-in: which form,
        # then which slice of it, then which category.
        #   Only where the task can act on a change — `reload_for_word_check`
        # is that contract. The record page has a slice line and no reload,
        # and needs no chooser anyway (a button per form).
        # ONE SENTENCE PER CASE, each whole for the translator. The form
        # field only where the task can act on a change; no category on the
        # syllable sort; {count} is the slice's word count, kept live.
        withform=hasattr(self.program.task,'reload_for_word_check')
        if syllables:
            template=(_("Looking at {form} {profile} words") if withform
                      else _("Looking at {profile} words"))
        else:
            template=(_("Looking at {form} {profile} {ps} words ({count})")
                      if withform
                      else _("Looking at {profile} {ps} words ({count})"))
        profile_var=self.program.settings.get_ui_var('profile_label',
                                                     self.profilevalue())
        fields={
            'form': dict(key='sliceftype',
                         var=self.program.settings.get_ui_var(
                             'sliceftype_label', self.wordcheckvalue()),
                         options_fn=self.wordcheckoptions,
                         setter=self.program.settings.setwordcheck,
                         tt=_("change which form of the word you are "
                              "working on"),
                         value_fn=self.wordcheckvalue),
            'profile': dict(key='profile', var=profile_var,
                            options_fn=self.profileoptions,
                            setter=self.program.settings.setprofile,
                            tt=_("change this syllable profile class")
                               if syllables
                               else _("change this syllable profile"),
                            value_fn=self.profilevalue),
            'ps': dict(key='ps',
                       var=self.program.settings.get_ui_var('ps_label',
                                                            self.psvalue()),
                       options_fn=self.psoptions,
                       setter=self.program.settings.setps,
                       tt=_("change this grammatical category"),
                       value_fn=self.psvalue)}
        self.prose_sentence('slice', template, fields, parent=line,
                            fmt_fn=lambda: {'count':
                                            self.program.slices.count()})
        # THE TRACE STAYS. The board's current-cell marker follows this
        # variable (`update_active_cell`), and it fires on any write —
        # including the one `_setlang` makes after the setter has run,
        # which is what keeps the marker and the working slice from
        # diverging.
        profile_var.trace_add("write", self.update_active_cell)
    def updatecvt(self):
        if 'cvt' not in self.labels:
            return
        # REFRESH, THEN RENDER. These two lines were the other way round, so
        # every explicit update painted the label from the PREVIOUS cvt:
        # the value reads `self.cvt`, and `makesliceattrs` is what re-reads
        # it from `params`. One step stale, every time (2026-09-29).
        self.makesliceattrs()
        self.labels['cvt']['text'].set(self.cvtvalue())
    def cvtvalue(self):
        return self.program.params.cvtdict()[self.cvt]['pl']
    def cvtoptions(self):
        """The check types this task may switch to.

        Same filter `getcvt` applied in the window this replaced: a sort
        task is not offered CV or VC."""
        tdict=self.program.params.cvtdict()
        skip=(('CV','VC')
              if getattr(self.program.task,'is_sort_task',False) else ())
        return [{'code':c,'name':tdict[c]['pl']}
                for c in tdict if c not in skip]
    def cvtline(self):
        # CLICK THE VALUE, NOT THE SENTENCE. This was a label bound to
        # `ui_settings.getcvt`, which raised a window ('Select Check Type')
        # around one choice. Kent, 2026-09-29, on the new check chooser
        # being hard to read: "it's hard to see with the extra settings
        # dialogs. Convert the rest of sort word syllables into composite
        # widgets." See the settings-prompts-in-one-window item.
        #   THE COMMA IS A DELIMITER, not a suffix. The phrase continues
        # into the check ("Checking Syllable Profiles, working on …") and a
        # msgid may not end in a lone comma, so it has to be a widget — but
        # `suffix` sits in its own cell with its own padding and rendered
        # "Checking Vowels ," (Kent, 2026-09-30). `delimit` is the mechanism
        # built for punctuation that must TOUCH the value: it draws its
        # labels with `ipadx: 0`, which is why the field-name quotes come
        # out as ‘Plural’ and not ‘ Plural ’. Empty opening delimiter,
        # comma closing.
        #   NOW ONE SENTENCE (2026-10-19): the comma is in the translated
        # text, and `prose_sentence` makes it the field's closing delimiter.
        self.newrow()
        line=ui.Frame(self.proseframe,row=self.irow,column=0,
                        columnspan=3,sticky='w')
        fields={'cvt': dict(key='cvt',
                            var=self.program.settings.get_ui_var(
                                'cvt_label', self.cvtvalue()),
                            options_fn=self.cvtoptions,
                            setter=self.program.settings.setcvt,
                            tt=_("change to other check types"),
                            value_fn=self.cvtvalue)}
        if self.cvt == 'T' and not self.program.status.checks():
            # No frames to choose from: the label's window is where they get
            # defined, so this one stays a label.
            self.prose_sentence('cvt', _("Checking {cvt},"), fields,
                                parent=line)
            self.toneframe(line)
            return
        # TONE TOO, since 2026-10-19 (Kent: "tone frame label still calls a
        # dialog"): the frame and group were labels opening a window each;
        # they are now this sentence's fields like every other check's —
        # cvttemplate words them for a frame.
        cvcheck_var=self.program.settings.get_ui_var('cvcheck_label',
                                                     self.cvcheckvalue())
        fields['check']=dict(key='cvcheck', var=cvcheck_var,
                             options_fn=self.cvcheckoptions,
                             setter=self.program.settings.setcheck,
                             tt=_("change this check"),
                             value_fn=self.cvcheckvalue)
        # NO GROUP FIELD ON AN x-CHECK: no group applies to a correspondence
        # check, and the old label returned '' for it — which left a
        # clickable empty string. Drawing nothing is the honest version.
        check=self.program.params.check()
        # (a tone frame is user-named: 'Exists' is not an x-check)
        if check and ('x' not in check or self.cvt == 'T'):
            fields['group']=dict(key='cvgroup',
                                 var=self.program.settings.get_ui_var(
                                     'cvgroup_label', self.cvgroupvalue()),
                                 options_fn=self.cvgroupoptions,
                                 setter=self.program.settings.setgroup,
                                 tt=_("change this group")
                                    if self.program.status.group()
                                    else _("specify one group"),
                                 value_fn=self.cvgroupvalue)
            self.prose_sentence('cvt', None, fields, parent=line,
                                template_fn=self.cvttemplate)
        else:
            self.prose_sentence('cvt', _("Checking {cvt}, working on {check}"),
                                fields, parent=line)
        # THE TRACE STAYS, for the reason it stays on the profile field: the
        # board's current-cell marker follows this variable, and it fires on
        # any write — including the one `_setlang` makes after the setter has
        # run, which keeps the marker and the working slice together.
        cvcheck_var.trace_add("write", self.update_active_cell)
    def cvttemplate(self):
        """The checking sentence for the current group: "= C" when there is
        one, nothing in front of "All groups"."""
        if self.cvt == 'T':
            if self.program.status.group():
                return _("Checking {cvt}, working on ‘{check}’ tone frame "
                         "(framed group: ‘{group}’)")
            # Translators: {group} shows "no framed group" here.
            return _("Checking {cvt}, working on ‘{check}’ tone frame "
                     "({group})")
        if self.program.status.group():
            return _("Checking {cvt}, working on {check} = {group}")
        # Translators: {group} shows "All groups" here.
        return _("Checking {cvt}, working on {check} {group}")
    def updatetoneframe(self):
        if 'toneframe' not in self.labels:
            return
        self.labels['toneframe']['text'].set(self.toneframelabel())
    def toneframelabel(self):
        """this label follows a comma, so no caps"""
        checks=self.program.status.checks()
        check=self.program.params.check()
        if not checks:
            return _("no tone frames defined.")
        elif check not in checks:
            return _("no tone frame selected.")
        else:
            return (_("working on ‘{check}’ tone frame").format(check=check))
    def toneframe(self,line):
        # log.info("toneframes: {}".format(self.program.toneframes))
        # log.info("maketoneframes: {}".format(self.program.toneframes))
        # log.info("checks: {}; check: {}".format(getattr(self,'checks'),
        #                                         getattr(self,'check')))
        self.labels['toneframe']={'text':self.program.settings.get_ui_var('toneframe_label', self.toneframelabel()),
                                'columnplus':1,
                                'cmd':self.program.task.getcheck,
                                'parent':line,
                                'tt':_("change this tone frame")}
        self.proselabel(**self.labels['toneframe'])
        self.program.settings.get_ui_var('toneframe_label').trace_add("write", self.update_active_cell)
    def updatetonegroup(self):
        if 'tonegroup' not in self.labels:
            return
        self.labels['tonegroup']['text'].set(self.tonegrouplabel())
    def tonegrouplabel(self):
        if None in [self.program.params.check(), self.program.status.group()]:
            self.program.params.check(), self.program.status.group()
            return _("(no framed group)")
        else:
            return (_("(framed group: ‘{group}’)").format(group=self.program.status.group()))
    def tonegroup(self,line):
        check=self.program.params.check()
        group=self.program.status.group()
        profile=self.program.slices.profile()
        # log.info("cvt: {}; check: {}".format(self.cvt,self.check))
        """Set appropriate conditions for each of these:"""
        if (not check or (check in self.program.status.checks(wsorted=True) and
            profile in self.program.status.profiles(wsorted=True))):
            cmd=self.program.task.getgroupwsorted
        elif (not check or (check in self.program.status.checks(tosort=True) and
            profile in self.program.status.profiles(tosort=True))):
            cmd=self.program.task.getgrouptosort
        elif (check in self.program.status.checks(toverify=True) and
            profile in self.program.status.profiles(toverify=True)):
            cmd=self.program.task.getgrouptoverify
        elif (check in self.program.status.checks(torecord=True) and
            profile in self.program.status.profiles(torecord=True)):
            cmd=self.program.task.getgrouptorecord
        else:
            cmd=None
        self.labels['tonegroup']={'text':self.program.settings.get_ui_var('tonegroup_label', self.tonegrouplabel()),
                                'columnplus':2,
                                'cmd':cmd,
                                'parent':line,
                                'tt':_("change this check")}
        self.proselabel(**self.labels['tonegroup'])
    def updatecvcheck(self):
        if 'cvcheck' not in self.labels:
            return
        self.labels['cvcheck']['text'].set(self.cvcheckvalue())
    def cvcheckvalue(self):
        # Pooled: the location's name (Sort.check_label), like the sort pages.
        label=getattr(getattr(self.program,'task',None),'check_label',None)
        if label and self.program.params.cvt() in ('C','V'):
            try:
                return label(self.program.params.check())[0]
            except Exception as e:
                log.info("status check label fell back: %s",e)
        return self.checkname(self.program.params.check())
    def checkname(self,c):
        # cvcheckname names a TONE check by its type ('T'), not its frame;
        # a frame's name is its code.
        if self.program.params.cvt() == 'T':
            return c or _("no tone frame selected")
        return self.program.params.cvcheckname(c)
    def cvcheckoptions(self):
        """The checks available in this slice, named.

        ON THE SYLLABLE SORT THESE ARE THE WORD CHECKS — the forms — as of
        plan 6 of the second-form flags audit, which is what makes this
        line a chooser rather than a statement. `cvcheckname(c)` names each
        one; it used to ignore its argument for cvt 'S' and name them all
        after the current form, so a two-entry list read the same twice
        (Kent, 2026-09-29: "I see whole citation twice?")."""
        checks=self.program.status.checks() or []
        return [{'code':c,'name':self.checkname(c) or c} for c in checks]
    def updatecvgroup(self):
        if 'cvgroup' not in self.labels:
            return
        self.labels['cvgroup']['text'].set(self.cvgroupvalue())
        self.refresh_sentences() #"= C" or nothing before "All groups"
    def cvgroupvalue(self):
        group=self.program.status.group()
        if not group:
            return self.nogroupname()
        # For syllable prep the bare code ('C'/'V'/'2') is cryptic; show the
        # human group name (e.g. 'consonant initial', '2 syllables').
        if self.program.params.cvt()=='σ' and \
                self.program.params.is_syllable_primitive_check():
            return str(self.program.params.syllable_group_name(
                            self.program.params.check(),group))
        return str(group)
    def cvgroupnames(self,g):
        if self.program.params.cvt()=='σ' and \
                self.program.params.is_syllable_primitive_check():
            return str(self.program.params.syllable_group_name(
                            self.program.params.check(),g))
        return str(g)
    def cvgroupoptions(self):
        """The groups this slice offers, plus "All groups".

        `groups_visible` is the same list the window used (`_getgroup`), and
        it is the one that drops NA — which is never a selectable group."""
        # Tone has no theoretical list (flagless groups() is None): its
        # groups are the sorted ones. Nor does a syllable profile check: its
        # groups are the profiles sorted in this class (Kent 2026-11-13).
        params=self.program.params
        sorted_only=(params.cvt() == 'T' or (params.cvt() == 'σ'
                            and not params.is_syllable_primitive_check()))
        kwargs={'wsorted':True} if sorted_only else {}
        try:
            groups=self.program.status.groups_visible(**kwargs) or []
        except Exception as e:
            log.info("no groups to offer: %s",e)
            groups=[]
        return ([{'code':None,'name':self.nogroupname()}]
                +[{'code':g,'name':self.cvgroupnames(g)} for g in groups])
    def nogroupname(self):
        """The no-group choice, worded the same in the line and the list."""
        if self.program.params.cvt() == 'T':
            return _("no framed group")
        return _("All groups")
    # The group field (in `cvtline`) was a label bound to `task.getgroup`,
    # which raised a window per cvt — 'Select Vowel', 'Select Consonant',
    # 'Select Framed Tone Group'. Kent, 2026-09-30: "getgroups should be
    # composite. any given page is asking for one set, right?" Right:
    # `_getgroup` builds ONE list, `groups_visible(cvt=…)`, and the per-cvt
    # branching was only the window's title. THE EXCEPTION IS THE CxV PATH,
    # which asks twice and is not converted — tracked as dead
    # (`cv_group_selection_dead.md`); `getgroup` stays for whatever calls it.
    def updatebuttoncolumns(self):
        if 'buttoncolumns' not in self.labels:
            return
        self.labels['buttoncolumns']['text'].set(self.buttoncolumnsvalue())
    def buttoncolumnsname(self,n):
        # TWO WHOLE MSGIDS, not a number plus an 's'. Singular and plural
        # are different sentences in most languages, and assembling one from
        # pieces is what the 2026-07-10 sweep found breaks catalogues.
        try:
            one=int(n) == 1
        except (TypeError,ValueError):
            one=True
        return _("1 column") if one else _("{n} columns").format(n=n)
    def buttoncolumnsvalue(self):
        return self.buttoncolumnsname(self.program.settings.buttoncolumns or 1)
    def buttoncolumnsoptions(self):
        return [{'code':n,'name':self.buttoncolumnsname(n)} for n in (1,2,3)]
    def buttoncolumnsline(self):
        # Was a label bound to `ui_settings.getbuttoncolumns` ('Select
        # Button Columns'). The sentence is now "Using 2 columns", with the
        # count as the clickable value — so the singular/plural lives in the
        # option NAMES and "Not using multiple button columns" becomes the
        # honest "Using 1 column".
        self.newrow()
        # Translators: {columns} is e.g. "2 columns" (of sort buttons).
        self.prose_sentence('buttoncolumns', _("Using {columns}"), {
            'columns': dict(key='buttoncolumns',
                            var=self.program.settings.get_ui_var(
                                'buttoncolumns_label',
                                self.buttoncolumnsvalue()),
                            options_fn=self.buttoncolumnsoptions,
                            setter=self.program.settings.setbuttoncolumns,
                            tt=_("change the number of columns used for "
                                 "sort buttons"),
                            value_fn=self.buttoncolumnsvalue)})
    def sortpooledvalue(self):
        return (_("groups of profiles") if self.program.sorting_pooled
                else _("one profile at a time"))
    def sortpooledoptions(self):
        return [{'code':'pooled','name':_("groups of profiles")},
                {'code':'single','name':_("one profile at a time")}]
    def updatesortpooled(self):
        if 'sortpooled' not in self.labels:
            return
        self.labels['sortpooled']['text'].set(self.sortpooledvalue())
    def sortpooledline(self):
        """Segmental sorting by groups of profiles (default) or one profile at a
        time (Kent 2026-11-25); the board highlights what "Sort!" will sort."""
        self.newrow()
        # Translators: {mode} is "groups of profiles" or "one profile at a time".
        self.prose_sentence('sortpooled', _("Sorting {mode}"), {
            'mode': dict(key='sortpooled',
                         var=self.program.settings.get_ui_var(
                             'sortpooled_label',self.sortpooledvalue()),
                         options_fn=self.sortpooledoptions,
                         setter=self.program.settings.setsortpooled,
                         tt=_("sort a check across every profile where it is "
                              "the same, or in one profile at a time"),
                         value_fn=self.sortpooledvalue)})
    def updatemaxslice(self):
        if 'maxslice' not in self.labels:
            return
        self.labels['maxslice']['text'].set(self.maxslicevalue())
    def maxslicevalue(self):
        # default 50 mirrors backend.core.analysis.MAX_SLICE (kept in sync by hand
        # to avoid the UI importing a backend constant)
        return str(getattr(self.program.settings,'syllable_max_slice',None)
                   or 50)
    def maxsliceoptions(self):
        # The same ladder the window offered.
        return [{'code':n,'name':str(n)}
                for n in (15,30,50,75,100,150,200,300)]
    def maxsliceline(self):
        # Was a label bound to `ui_settings.getmaxslice` ('Select Words Per
        # Page'). The explanation the window carried in its body has nowhere
        # to go on a prose line, so it is the tooltip.
        self.newrow()
        self.prose_sentence('maxslice', _("Showing {n} words per page"), {
            'n': dict(key='maxslice',
                      var=self.program.settings.get_ui_var(
                          'maxslice_label', self.maxslicevalue()),
                      options_fn=self.maxsliceoptions,
                      setter=self.program.settings.setmaxslice,
                      tt=_("change how many words appear per page when "
                           "sorting syllables — fewer means each page "
                           "appears faster but there are more of them; tune "
                           "to this machine"),
                      value_fn=self.maxslicevalue)})
    # THREE DEAD UPDATERS, FIXED WITH THE CONVERSION (2026-09-30). Both
    # `maxes` updaters guarded on `'maxes' in self.labels` and wrote
    # `labels['maxes']` — a key `maxes()` never creates; it makes
    # `maxprofiles` and `maxpss`. So both returned early, always.
    # `updatemulticheckscope` guarded on and wrote `labels['cvgroup']`,
    # a different line's key, so it would have overwritten the GROUP with
    # the scope text had it ever run. Same class as the `get_ui_var` freeze:
    # a label that nothing can repaint.
    def updatemaxprofiles(self):
        if 'maxprofiles' not in self.labels:
            return
        self.labels['maxprofiles']['text'].set(self.maxprofilesvalue())
    def maxprofilesvalue(self):
        return str(self.program.settings.maxprofiles)
    def updatemaxpss(self):
        if 'maxpss' not in self.labels:
            return
        self.labels['maxpss']['text'].set(self.maxpssvalue())
    def maxpssvalue(self):
        return str(self.program.settings.maxpss)
    def maxoptions(self):
        """1–9, as both windows offered."""
        return [{'code':n,'name':str(n)} for n in range(1,10)]
    def maxes(self):
        # Was two labels, each raising a window ('Select Maximum Number of
        # Syllable Profiles', '…of Lexical Categories'). The semicolon is a
        # delimiter rather than a suffix, for the reason the cvt line's
        # comma is: a suffix sits in its own padded cell and renders
        # "Max profiles: 5 ;".
        self.newrow()
        self.prose_sentence('maxes',
            _("Max profiles: {profiles}; Max lexical categories: {pss}"), {
            'profiles': dict(key='maxprofiles',
                             var=self.program.settings.get_ui_var(
                                 'maxprofiles_label', self.maxprofilesvalue()),
                             options_fn=self.maxoptions,
                             setter=self.program.settings.setmaxprofiles,
                             tt=_("change how many syllable profiles to "
                                  "report"),
                             value_fn=self.maxprofilesvalue),
            'pss': dict(key='maxpss',
                        var=self.program.settings.get_ui_var(
                            'maxpss_label', self.maxpssvalue()),
                        options_fn=self.maxoptions,
                        setter=self.program.settings.setmaxpss,
                        tt=_("change how many lexical categories to report "
                             "(2 = Noun and Verb)"),
                        value_fn=self.maxpssvalue)})
    def updatemulticheckscope(self):
        if 'multicheckscope' not in self.labels:
            return
        self.labels['multicheckscope']['text'].set(
                                            self.multicheckscopevalue())
    def multicheckscopename(self,cvts):
        """The name of one scope choice — the SAME words on the line and in
        its option list. The line used `cvtstodoprose`, the list added
        "(only)", so the two read differently, and could drift apart in a
        translation (Kent, 2026-10-19). Named in ONE order (the app's cvt
        order), so ['C','V'] and ['V','C'] read the same."""
        order=list(self.program.params.cvts())
        cvts=sorted(cvts, key=lambda c: order.index(c) if c in order
                                        else len(order))
        name=unlist([self.program.params.cvtdict()[i]['pl'] for i in cvts])
        if len(cvts) == 1:
            # One sentence, not name + ' ' + "(only)" (2026-10-19).
            # Translators: {kinds} is one kind of check, e.g. "Vowels".
            name=_("{kinds} (only)").format(kinds=name)
        return str(name)
    def multicheckscopevalue(self):
        cvts=(getattr(self.program.task,'cvtstodo',None)
              or getattr(self.program.ui_settings,'cvtstodo',None) or ['V'])
        return self.multicheckscopename(list(cvts))
    def multicheckscopeoptions(self):
        """Every combination of check types, each ONE pick.

        NOT a multi-select, which is why this converts at all: the window
        this replaces already enumerated the combinations and offered them
        as single choices, with `code` a LIST of cvts — exactly the shape
        `_setlang` maps back for the setter. Tone is excluded, as it was
        there: it is not a segmental check."""
        cvts=[[i] for i in self.program.params.cvts()]
        if ['T'] in cvts:
            cvts.remove(['T'])
        done=cvts[:]
        for j in cvts[:2]+[[i[0] for i in cvts[:2]]]:
            done+=[j+i for i in cvts
                   if i[0] not in j
                   if set(j+i) not in [set(k) for k in done]]
        done+=[[i[0] for i in cvts]]
        return [{'code':opt,'name':self.multicheckscopename(opt)}
                for opt in done]
    def multicheckscope(self):
        # Was a label raising 'Select Scope of Checks'.
        if not hasattr(self.program.task,'cvtstodo'):
            self.program.task.cvtstodo=['V']
        self.newrow()
        # Translators: {kinds} is e.g. "Vowels" or "Consonants and Vowels".
        self.prose_sentence('multicheckscope', _("Run all checks for {kinds}"),
            {'kinds': dict(key='multicheckscope',
                           var=self.program.settings.get_ui_var(
                               'multicheckscope_label',
                               self.multicheckscopevalue()),
                           options_fn=self.multicheckscopeoptions,
                           setter=self.program.settings.setmulticheckscope,
                           tt=_("change which kinds of check to run"),
                           value_fn=self.multicheckscopevalue)})
    def updateparserasklevel(self):
        if 'parserasklevel' not in self.labels:
            return
        self.labels['parserasklevel']['text'].set(
                                            self.parserlevelvalue('ask'))
    def updateparserautolevel(self):
        if 'parserautolevel' not in self.labels:
            return
        self.labels['parserautolevel']['text'].set(
                                            self.parserlevelvalue('auto'))
    def parserlevelvalue(self, which):
        """The name of the level currently set for `which` ('ask' or 'auto').

        THE PARSER IS NOT THERE YET when the status frame is first built —
        "'WordCollectnParsewRecordings' object has no attribute 'parser'" is
        a normal line in a healthy log — so this has to answer something.
        `updateparserasklevel`/`…autolevel` fill it in once the parser
        exists; until then an empty string is the honest answer and the row
        shows only its name.
          An UNRECOGNISED level shows as its own code rather than as
        nothing: the odd value is the thing worth seeing, which is the same
        rule `sound_ui._describe` follows."""
        try:
            parser=self.program.task.parser
        except AttributeError as e:
            # SAY "LOADING", NOT NOTHING. The task assigns `self.parser` in
            # its own __init__ (lexicon.py:2196) — AFTER the window and this
            # status frame have been built — so an empty row here is normal
            # for a moment and a blank one reads as broken (Kent, 2026-09-16:
            # 'maybe say "...loading"?'). `parserlevels` schedules a re-read,
            # so this is what is on screen until that lands.
            log.info("parser not ready for its levels yet ({})".format(e))
            return _("…loading")
        level=getattr(parser, which, None)
        try:
            return str(parser.levels()[level])
        except (AttributeError, KeyError, TypeError) as e:
            log.info("parse level %r has no name (%r); showing it as-is",
                     level, e)
            return '' if level is None else str(level)

    def parserleveloptions(self):
        """`getparserlevels()` answers in (code, name) TUPLES, highest first.

        Not the `{'code','name'}` dicts the language lines use — the option
        lists in this app come in both shapes (and in bare strings, and in
        2/3/4-tuples; `ButtonFrame.regularize_choice` exists to cope), and
        assuming the dict one here got "tuple indices must be integers"
        logged and an empty list offered (Kent, 2026-09-16). The ORDER is
        deliberate and preserved: `getparserlevels` sorts by code descending
        so the strictest match is first."""
        try:
            levels=self.program.task.getparserlevels() or []
        except AttributeError as e:
            log.info("Error loading parser levels: {}".format(e))
            return []
        return [{'code':code,'name':str(name)} for code,name in levels]

    def parserlevels(self):
        # STRICT LISTS, both: a parse level is one of the parser's own, and
        # there is nothing sensible to type. Kent, 2026-09-15: "others are
        # strict lists".
        self.newrow()
        self.prose_sentence('parserasklevel',
            _("Parse with confirmation at {parser_levels}"),
            {'parser_levels': dict(
                key='parserasklevel',
                var=self.program.settings.get_ui_var(
                    'parserasklevel_label', self.parserlevelvalue('ask')),
                options_fn=self.parserleveloptions,
                setter=self.program.settings.setparserasklevel,
                tt=_("change this confirmed parse level"),
                value_fn=lambda: self.parserlevelvalue('ask'))})
        self.newrow()
        self.prose_sentence('parserautolevel',
            _("Parse automatically at {parser_levels}"),
            {'parser_levels': dict(
                key='parserautolevel',
                var=self.program.settings.get_ui_var(
                    'parserautolevel_label', self.parserlevelvalue('auto')),
                options_fn=self.parserleveloptions,
                setter=self.program.settings.setparserautolevel,
                tt=_("change this auto parse level"),
                value_fn=lambda: self.parserlevelvalue('auto'))})
        self._reread_parser_levels()

    def _reread_parser_levels(self, tries=6):
        """Fill the parse-level rows in once the parser exists.

        THE ROWS ARE BUILT BEFORE THE PARSER IS. `self.parser` is assigned in
        the task's own `__init__` (lexicon.py:2196), which runs after the
        window and this frame — so the two rows can only say "…loading" when
        first drawn, and nothing then told them to look again:
        `updateparserasklevel` is called by the SETTER, i.e. only if the user
        changes the level themselves.
          Polling rather than a callback because the parser is created in
        backend/core, which has no frontend imports by design and must not
        acquire one to notify a label. Bounded: six looks, half a second
        apart, then it stops and the rows keep whatever they have. Stops
        early as soon as there is something real to show.
        """
        if tries <= 0:
            return
        self.updateparserasklevel()
        self.updateparserautolevel()
        if str(self.parserlevelvalue('ask')) not in ('', _("…loading")):
            return
        try:
            self.after(500, lambda: self._reread_parser_levels(tries - 1))
        except Exception as e:
            log.info("couldn't schedule a parse-level re-read (%r)", e)
    def updatesensetodo(self):
        if 'sensetodo' not in self.labels:
            return
        self.labels['sensetodo']['text'].set(self.sensetodovalue())
    def sensetodovalue(self):
        t=self.program.task
        if getattr(t,'sensetodo',None) is not None:
            return str(t.sensetodo.formatted(t.analang,t.glosslangs))
        return _("all words")

    def sensetodooptions(self):
        """Every sense, by its formatted name, plus "all words" to clear it.

        NO LETTER BUCKETS. Picking a sense took TWO windows — one asking
        "What letter does your sense start with?" over first-letter (or
        first-two-letter) buckets, then a second listing the senses in that
        bucket. The buckets were never the question the user had; they
        existed because a flat list of every sense is too long to present as
        a column of buttons, and 15 was the threshold at which one letter
        stopped being enough to cut it down (`getsensetodo`).
          A field you can type into does that job directly: the list narrows
        as you type, which is what the letters were approximating, and the
        answer is one action instead of three. Kent, 2026-09-15: "convert
        from current two window form to search and selectable box".
        """
        t=self.program.task
        senses=[{'code':s,
                 'name':str(s.formatted(t.analang,t.glosslangs))}
                for s in self.program.db.senses
                if s.unformatted(t.analang,t.glosslangs)]
        senses.sort(key=lambda o: o['name'])
        # FIRST, so "go back to everything" is not at the end of 1700 rows.
        return [{'code':None,'name':_("all words")}]+senses

    def sensetodo(self):
        self.newrow()
        # EDITABLE SO IT CAN BE SEARCHED, but `allow_new=False`: the codes
        # here are sense objects, so a typed string that matches nothing is
        # a search that found nothing rather than a new sense.
        # Translators: {sense} is one word with its gloss, or "all words".
        self.prose_sentence('sensetodo', _("Parsing {sense}"), {
            'sense': dict(key='sensetodo',
                          var=self.program.settings.get_ui_var(
                              'sensetodo_label', self.sensetodovalue()),
                          options_fn=self.sensetodooptions,
                          setter=self.program.task.setsensetodo,
                          tt=_("change this sense to do"),
                          editable=True, allow_new=False,
                          value_fn=self.sensetodovalue)})
    def redofinalbuttons(self):
        if hasattr(self,'bigbutton') and self.bigbutton.winfo_exists():
            self.bigbutton.destroy()
        self.finalbuttons()
    def finalbuttons(self):
        # self.opts['row']+=6
        if self.is_descendant_of(self.program.taskchooser):
            return
        # A report's window is built BEFORE the report sets `do`, so this ran
        # once with nothing to put on the button and logged an ERROR every
        # time ("no attribute 'do'"). The report rebuilds the button
        # (redofinalbuttons) once `do` exists; wait for that.
        if (getattr(self.program.task,'is_report',False)
                and not hasattr(self.program.task,'do')):
            log.info("report button: waiting for the report to set `do`")
            return
        self.newrow()
        # log.info(f"{self.is_descendant_of(self.program.taskchooser)=}")
        try:
            # log.info(f"{self.program.mainwindow=}")
            # assert not self.program.mainwindow.is_chooser
            # log.info(f"{self.program.task=}")
            kwargs=self.program.task.dobuttonkwargs()
            if kwargs is None: # no big button (Transcribe Texts: its board's rows)
                return
            self.bigbutton=self.button(**kwargs)
        # except AssertionError:
        #     pass
        except Exception as e:
            log.error(f"Problem: {e}")
    # `makesecondfieldsOK` DELETED 2026-09-29. Its own docstring asked "Not
    # called anywhere?" and the answer was no — see plan 7 of
    # the second-form flags audit. It was also the last
    # `isinstance(self.program.task, Parse)` dispatch in this file, which the
    # flag-based approach replaced everywhere else.
    """Right side"""
    def maybeboard(self):
        if not self.winfo_exists(): #stale after()/post-wait call; this frame's
            log.info("maybeboard: frame gone; no board built")
            return                  #window was destroyed (e.g. task switch)
        if hasattr(self,'leaderboard') and type(self.leaderboard) is ui.Frame:
            self.leaderboard.destroy()
        self.leaderboard=ui.Frame(self,row=0,column=1,sticky='') #nesw
        #Given the line above, much of the below can go, but not all?
        # ORDER RESTORED 2026-08-28. I had moved this check ABOVE the
        # destroy+recreate, reasoning that a task wanting no board shouldn't
        # silently discard the existing one. That was speculative — I never
        # confirmed this branch was the one being taken — and it changed real
        # control flow: on this path `self.leaderboard` was then never created
        # at all, where before it always existed as an empty Frame. Reverted
        # while a data regression is being chased; the logging stays, since
        # that is what the branch was missing in the first place.
        if self.program.task.no_leaderboard:
            log.info("maybeboard: task wants no leaderboard; empty board")
            return
        if hasattr(self.program.task,'buildboard'): # a task's own board (Transcribe Texts)
            scroll=self.program.task.buildboard(self.leaderboard)
            if scroll is not None: # its ScrollingFrame: sized only on reflow
                self._reflow_board_soon(scroll)
            return
        if self.program.task.icon_leaderboard or not self.program.taskchooser.doneenough['collectionlc']:
            self.makenoboard()
            return
        if self.program.task.glyph_leaderboard:
            self.makeglyphtable()
            return
        profileori=self.program.slices.profile()
        self.program.status.cull() #remove nodes with no data
        if self.cvt in self.program.status:
            # THE SYLLABLE SORT HAS NO ps. Its nodes sit under SYLLABLE_PREP_PS
            # ('*'), not the live category (2026-09-30, the
            # syllable-sort-is-not-per-ps item) — but this gate kept asking
            # whether the LIVE ps had a node, which it never does for σ, so
            # the syllable board fell through to "No Progress board" on every
            # open since that day. Found 2026-10-02 verifying the σ migration
            # (Kent: "syllable profiles doesn't get a status table … maybe
            # that was already broken"). It was.
            ps_key=(self.program.params.SYLLABLE_PREP_PS if self.cvt=='σ'
                    else self.ps)
            if ps_key in self.program.status[self.cvt]: #because we cull, this == data is there.
                if self.cvt == 'T':
                    if self.ps in self.program.toneframes:
                        self.makeprogresstable()
                        return
                    else:
                        log.info("Ps {} not in toneframes ({})".format(self.ps,
                                self.program.toneframes))
                elif self.cvt == 'σ':
                    # Task 1 (prep) board until the three primitive checks are
                    # fully verified; then the Task-2 profile-class board.
                    if self.program.params.syllable_prep_complete(self.ps):
                        self.makeSyllableprogresstable()
                    else:
                        self.makeSyllableprepboard()
                    return
                else:
                    self.makeprogresstable()
                    return
        else:
            log.info("cvt {} not in status {}".format(self.cvt,
                                                            self.program.status))
        self.makenoboard()
    def boardtitle(self):
        titleframe=ui.Frame(self.leaderboard)
        titleframe.grid(row=0,column=0,sticky='n')
        cvtdict=self.program.params.cvtdict()
        # NO ps IN THE SYLLABLE TITLE. "Progress for Noun" over a syllable
        # board said the work was per-category, which it is not — a
        # cvprofile is a fact about the form (2026-09-30, the
        # syllable-sort-is-not-per-ps item). The segmental boards keep it:
        # there the slice genuinely IS (profile × ps).
        if self.program.params.cvt()=='σ':
            ui.Label(titleframe, text=_('Syllable profile progress'),
                     font='title', row=0,column=1,sticky='nwe',padx=10)
            return
        ui.Label(titleframe, text=_('Progress for'), font='title',
                row=0,column=1,sticky='nwe',padx=10)
        pstext=self.ps
        if (self.program.params.cvt() in ('C','V')
                and getattr(self.program,'sorting_all_ps',False)):
            pstext=_("all") # "Progress for all", as the prose (Kent 2026-12-02)
        if not self.mainrelief:
            lps=ui.Label(titleframe,text=pstext,anchor='c',font='title')
        else:
            lps=ui.Button(titleframe,text=pstext, anchor='c',
                            relief=self.mainrelief, font='title')
        lps.grid(row=0,column=2,ipadx=0,ipady=0)
        ttps=ui.ToolTip(lps,_("Change Part of Speech"))
        lps.bind('<ButtonRelease-1>',self.program.ui_settings.getps)
    def _reflow_board_soon(self,scroll,tries=10):
        """Reflow a board's ScrollingFrame AFTER the window is actually mapped.

        NEVER call reflow() inline from a board builder. maybeboard() runs from
        maybeverifysyllables() inside a Tk callback, moments after
        runwindowcleanup() called deiconify() on the task window — the map is
        still QUEUED. reflow() drains synchronously (update_idletasks), and
        XWayland deadlocks draining a backlog into a window that is not mapped
        yet: the same hazard spelled out at ui_tkinter.py:1411-1415 for
        waitdone(). Calling it inline wedged the app in
        _configure_canvas→update_idletasks (Kent 2026-08-28).

        So: schedule it, and before draining, CHECK the toplevel is viewable —
        retrying briefly if not, giving up rather than blocking. A board that
        stays unreflowed is invisible, which is bad; a wedged app is worse."""
        def go(n=tries):
            try:
                if not scroll.winfo_exists():
                    return
                top=scroll.winfo_toplevel()
                if not top.winfo_viewable():
                    if n>0:
                        self.after(50,lambda:go(n-1))
                    else:
                        log.info("board reflow skipped: window never mapped")
                    return
                scroll.reflow()
            except Exception as e:
                log.info("board reflow failed: %s", e)
        try:
            self.after_idle(go)
        except Exception as e:
            log.info("could not schedule board reflow: %s", e)
    def makenoboard(self):
        log.info("No Progress board")
        try:
            self.boardtitle()
        except Exception:
            log.info("Problem making board title")
        self.noboard=ui.Label(self.leaderboard,
                            image=self.theme.photo['transparent'],
                            text='', pady=50,
                            # background=self.theme.background
                            ).grid(row=1,column=0,sticky='we')
        # self.frame.update()
    def makeCVprogresstable(self):
        self.boardtitle()
        self.leaderboardtable=ui.Frame(self.leaderboard)
        self.leaderboardtable.grid(row=1,column=0)
        notext=_("Nothing to see here...")
        ui.Label(self.leaderboardtable,text=notext).grid(row=1,column=0)
        # self.frame.update()
    def makeglyphbutton(self,glyph,row=None):
        if row is None:
            row=self.glyphscroll.content.nrows()
        f=self.glyphbuttons[glyph]=ui.Frame(self.glyphscroll.content,r=row)
                            # r=len(self.glyphscroll.content.winfo_children()))
        l=ui.Label(f, text=glyph, font='read', width=3, c=0, sticky="EW")
        # LEFT-ALIGNED ROWS (Kent 2026-12-02: the letter rows sat centred in the
        # space beside their letter, each at a different x). Column 1 takes the
        # row's spare width, so the button frame's sticky W puts it flush left.
        f.grid_columnconfigure(1, weight=1)
        fn=lambda x=glyph:self.program.task.makewindow(x)
        bf=SortGlyphGroupButtonFrame(f, self.program.task,
                                    group=glyph,
                                    on_select=fn,
                                    joinable=True, # drag a letter onto another
                                    column=1, sticky="W")
        bf.on_glyph_board=self # its drop joins letters here (_board_join)
        if not bf.hasexample:
            log.info(f"deleting empty button for '{glyph}'")
            l.destroy()
            bf.destroy()
    def board_join_repair(self, keep, gone):
        """After a drag-join on this Letters page: drop `gone`'s row and rebuild
        `keep`'s (its groups now include `gone`'s) IN ITS OWN PLACE (Kent
        2026-12-03: it was rebuilt at the end of the list)."""
        keep_at=None
        for g in (gone, keep):
            row=self.glyphbuttons.pop(g, None)
            if row is not None:
                if g==keep:
                    try:
                        keep_at=int(row.grid_info()['row'])
                    except Exception as e:
                        log.info("letters page: row of %s unknown (%s); "
                                 "rebuilding it at the end", g, e)
                try:
                    row.destroy()
                except Exception as e:
                    log.info("letters page: couldn't remove row %s: %s", g, e)
        if keep in set(self.program.alphabet.glyphs()):
            self.makeglyphbutton(keep,row=keep_at)
        try:
            self.glyphscroll.reflow()
        except Exception as e:
            log.info("letters page reflow after join failed: %s", e)
    def makeglyphtable(self):
        self.glyphscroll=ui.ScrollingFrame(self.leaderboard,row=1,column=0)
        self.glyphbuttons={}
        self.updateglyphbuttons()
    def updateglyphbuttons(self):
        """This ultimately should cover all C or V, across checks and
        ps-profiles"""
        # groups=self.program.status.all_groups_verified_for_cvt()
        groups=set(self.program.alphabet.glyphs())
        for k in set(self.glyphbuttons)-groups:
            self.glyphbuttons[k].destroy()
        for k in groups-set(self.glyphbuttons):
            self.makeglyphbutton(k)
        self.glyphscroll.reflow()  # grow canvas to cover the (re)built glyph buttons
    def activate_cell(self,cell):
        if getattr(cell,'is_active_cell',False): #again: would store active as inactive
            self._active_cell=cell
            return
        # Not cell['background']: a cell is clicked while hovered, and tkinter's
        # hover colour is in there then (Kent 2026-11-11: the highlight stayed
        # on an earlier cell). resting_background is the colour off hover.
        rest=getattr(cell,'resting_background',None)
        cell.inactive_background=rest() if rest else cell['background'] #for deactivate
        cell.inactive_command=cell['command'] #store for deactivate
        cell.rest_background=cell['activebackground'] #hover's Leave restores this
        cell.configure(background=cell['activebackground'])
        # The click STAYS. It was swapped for donothing, on the idea that
        # choosing the current cell again changes nothing — but the board can
        # be behind the real selection (a reverify from a letter page moves it),
        # and then the cell the user can see as current was the one they
        # couldn't choose; pool cells, highlighted too, were dead the same way
        # (Kent 2026-11-30). Re-setting the same profile/check is harmless.
        cell.is_active_cell=True
        self._active_cell=cell
    def deactivate_cell(self,cell):
        cell.rest_background=None
        cell.is_active_cell=False
        cell.configure(background=cell.inactive_background)
        cell.configure(command=cell.inactive_command)
    def update_active_cell(self,*args):
        if not hasattr(self,'_cells'): #This may be called without a table
            return
        log.info(f"update_active_cell {args=}")
        if self.program.params.cvt()=='σ': #cells keyed by profile class (the slice)
            new_cell=self._cells.get(self.program.slices.profile())
        else:
            new_cell=self._cells.get((self.program.slices.profile(),
                                        self.program.params.check()))
        if new_cell and new_cell.winfo_exists():
            if self._active_cell and self._active_cell.winfo_exists():
                self.deactivate_cell(self._active_cell)
            self.activate_cell(new_cell)
        self._highlight_pool()
    def _highlight_pool(self):
        """Sorting by groups of profiles (Kent 2026-11-25): highlight, beside the
        current cell, every cell of its pool — together they are what "Sort!"
        will sort. The status window still names the one profile selected."""
        for cell in getattr(self,'_pool_cells',[]):
            if cell is not self._active_cell and cell.winfo_exists():
                self.deactivate_cell(cell)
        self._pool_cells=[]
        if (not self.program.sorting_pooled
                or self.program.params.cvt() not in ('C','V')):
            return
        from backend.core import locations
        profile=self.program.slices.profile()
        loc=locations.check_location(profile,self.program.params.check())
        if not loc:
            return
        main=self._active_cell
        for key,cell in self._cells.items():
            if (isinstance(key,tuple) and len(key)==2 and cell is not main
                    and locations.check_location(*key)==loc and cell.winfo_exists()):
                self.activate_cell(cell)
                self._pool_cells.append(cell)
        self._active_cell=main
    def update_active_prep_cell(self):
        """Move the syllable-PREP board highlight to the selected slice
        (program.syllable_preferred_slice). Light counterpart to
        update_active_cell, but the prep cells are keyed by (check,group,idx)
        rather than profile, so it has its own lookup."""
        if not hasattr(self,'_cells'):
            return
        new_cell=self._cells.get(
                    getattr(self.program,'syllable_preferred_slice',None))
        if new_cell and new_cell.winfo_exists():
            if self._active_cell and self._active_cell.winfo_exists():
                self.deactivate_cell(self._active_cell)
            self.activate_cell(new_cell)
    def sync_active_cell(self):
        """Update leaderboard highlight to match current profile/check."""
        if not hasattr(self,'_cells'):
            return
        if self.program.params.cvt()=='σ': #cells keyed by profile class (the slice)
            new_cell=self._cells.get(self.program.slices.profile())
        else:
            profile=self.program.slices.profile()
            check=self.program.params.check()
            new_cell=self._cells.get((profile,check))
        if new_cell is self._active_cell:
            return
        if self._active_cell and self._active_cell.winfo_exists():
            self.deactivate_cell(self._active_cell)
        if new_cell and new_cell.winfo_exists():
            self.activate_cell(new_cell)
        if self.program.params.cvt()!='σ':
            self._highlight_pool()
    def updateprofilencheck(self,profile,check):
        # new_cell=self._cells.get((profile,check))
        # if new_cell and new_cell.winfo_exists():
        #     if self._active_cell and self._active_cell.winfo_exists():
        #         self.deactivate_cell(self._active_cell)
        #     self.activate_cell(new_cell)
        self.program.slices.profile(profile)
        self.program.params.check(check)
        self.update_active_cell()
        #above is table, below is prose.
        self.updateprofile()
        if self.program.params.cvt() == 'T':
            self.updatetoneframe()
        else:
            self.updatecvcheck()
    def _syllable_primitives_verified(self,ps):
        """The profile-class slices aren't defined until every slice of the three
        primitive checks (#C/C#/syls) has been HUMAN-verified — presort alone
        isn't enough. Delegates to the one canonical predicate (params)."""
        return self.program.params.syllable_prep_complete(ps)
    def _prep_board_data(self,ps):
        """The current Task-1 prep slice reader for the board: the existing
        SyllableSliceDict if the prep driver built one for this ps, else a fresh
        one. Calls build() so the (session-local) slice index is populated from
        the durable LIFT membership — needed because the index isn't persisted, so
        after a restart the board would otherwise be empty until the user re-ran
        prep. build() writes no LIFT data; it only assigns the in-memory index and
        refreshes the node cache, so it's safe to call from this render path."""
        sl=getattr(self.program,'syllable_slices',None)
        ftype=self.program.params.ftype()
        if sl is None or sl.ps!=ps or sl.ftype!=ftype:
            sl=SyllableSliceDict(self.program,ps,ftype)
        sl.build()
        return sl
    def makeSyllableprepboard(self):
        """Task-1 (syllable PREP) status board: columns = the primitive-check
        groups (#C #V | C# V# | 1 2 3 …) under check headers, ragged rows = the
        stable ≤MAX_SLICE slices within each group. Each cell shows the live word
        count, dressed verified (✓) / not (bordered); clicking verifies that slice
        next. See the syllable-sort redesign."""
        self._cells={}
        self._active_cell=None
        params=self.program.params
        ps=self.program.slices.ps()
        sl=self._prep_board_data(ps)
        # Keys are the PRIMITIVE check names; the column labels returned below
        # ('#C' '#V' 'C#' 'V#') are display text and stay as they are
        # (Kent 2026-12-04: primitives renamed #C→#_, C#→_#).
        checkheads={'#_':_("Word-initial"),'_#':_("Word-final"),
                    'syls':_("Syllables")}
        def collabel(check,group):
            if check=='#_':
                return '#C' if group=='C' else '#V'
            if check=='_#':
                return 'C#' if group=='C' else 'V#'
            return str(group)
        # columns = (check, group, slice indices) in check order; rows = slices.
        # Build the column plan first and bail to NO board if there are no slices
        # to show yet — don't render a header-only skeleton (as elsewhere, the
        # board appears only once there's data). Slices exist only after the user
        # has run prep (which assigns them); the board is a read-only view.
        colplan=[]
        for check in sl.CHECKS:
            for group in sl.groups_of(check):
                idxs=sl.slices_of(check,group)
                if idxs:
                    colplan.append((check,group,idxs))
        if not colplan:
            self.makenoboard()
            return
        self.boardtitle()
        leaderscroll=ui.ScrollingFrame(self.leaderboard)
        leaderscroll.grid(row=1,column=0)
        table=self.leaderboardtable=leaderscroll.content
        # header row 0 = check name (colspan over its groups), row 1 = group label
        gc=1
        for check in sl.CHECKS:
            groups=[(g,idxs) for (c,g,idxs) in colplan if c==check]
            if not groups:
                continue
            ui.Label(table,text=checkheads.get(check,check),font='reportheader',
                    row=0,column=gc,columnspan=len(groups),sticky='s',padx=4)
            for group,idxs in groups:
                ui.Label(table,text=collabel(check,group),font='reportheader',
                        row=1,column=gc,sticky='s',padx=4)
                done=set(sl._node(check).get('done',[]))
                for ri,idx in enumerate(idxs):
                    wc=sl.count(check,group,idx)
                    verified=sl.encode(group,idx) in done
                    tb=ui.Button(table,relief='flat',bd=0,
                            text=('✓ ' if verified else '')+str(wc),
                            cmd=lambda c=check,g=group,i=idx:
                                self.program.task.select_prep_slice(c,g,i),
                            anchor='c',padx=0,pady=0)
                    if not verified:
                        tb.configure(highlightthickness=3,
                                    highlightbackground=tb.theme.white)
                    self._cells[(check,group,idx)]=tb
                    ui.ToolTip(tb,"{}\n{}".format(
                            params.syllable_group_name(check,group),
                            _("Verified") if verified
                            else _("{n} words to verify (part {x})").format(
                                            n=wc,x=idx+1)))
                    tb.grid(row=ri+2,column=gc,ipadx=0,ipady=0,sticky='nesw')
                gc+=1
        # Click selects only (like the profile-class board); the 'Sort!' button acts.
        # Highlight the active slice: the user's selection if still pending, else
        # the next one the app would verify.
        pref=getattr(self.program,'syllable_preferred_slice',None)
        active=pref if (pref in self._cells and pref and sl._slice_pending(*pref)) \
                    else sl._first_pending_slice()
        if active in self._cells:
            self.activate_cell(self._cells[active])
        # Reflow, or none of the above is visible — see makeSyllableprogresstable.
        self._reflow_board_soon(leaderscroll)
    def makeSyllableprogresstable(self):
        """2-D syllable progress board, shown only once the three primitive
        checks (#C/C#/syls) are VERIFIED. Rows = syllable count; columns grouped
        hierarchically as initial (consonant/vowel, colspan) × final
        (consonant/vowel). Each cell is the Beg+count+End profile class,
        showing its word count, dressed verified (✓) / not (bordered) / active
        (highlighted); clicking sets the current slice. See
        the sort-syllables design."""
        self._cells={}
        self._active_cell=None
        params=self.program.params
        status=self.program.status
        ps=self.program.slices.ps()
        # THE SYLLABLE STATE CARRIES NO ps (2026-09-30). A cvprofile and its
        # profile class are facts about the FORM, so their sorted/verified
        # state is one wordlist-wide record, read here under
        # `SYLLABLE_PREP_PS` — the key prep has always used. Reading it under
        # the live ps showed a class as unfinished because the work had been
        # recorded under a different category. See the
        # syllable-sort-is-not-per-ps item.
        #   `ps` above is still read, for `_syllable_primitives_verified`
        # and the title; the CELLS no longer key on it.
        prep_ps=params.SYLLABLE_PREP_PS
        ftype=params.ftype()
        sentinel=params.SYLLABLE_SLICE_SENTINEL
        if not self._syllable_primitives_verified(ps):
            # profile classes aren't defined until the 3 primitives are verified
            log.info("Task-2 board: primitives not verified for ps=%s → blank "
                     "board (makenoboard renders an EMPTY spacer, so this is "
                     "the full-screen blank page the user sees)", ps)
            self.makenoboard()
            return
        # Bucket the ps words by profile class (Beg+count+End). Two indicators, same
        # meaning as every sort board (ADR 0003): a word's SORT VALUE is its lc
        # annotation (which profile it's sorted into); a word is UNSORTED if it has
        # none → that drives the cell's white border (like segmental 'tosort'). The
        # per-profile '+' is VERIFICATION, read from the node's membership-keyed
        # 'done'. So bucket the profile distribution by the sort annotation (NOT
        # cvprofilevalue), and count the unsorted words per profile class separately.
        analang=self.program.db.analang
        counts={}; begends=set(); sylset=set(); pc_profiles={}; pc_unsorted={}
        for s in self.program.slices.senses(ps=ps,profile=sentinel):
            pc=params.profile_class_of_sense(s,ftype=ftype)
            if not pc:
                continue
            counts[pc]=counts.get(pc,0)+1
            ann=s.annotationvaluebyftypelang(ftype,analang,ftype) # sort value
            if not ann or ann in ('NA','Invalid'):
                pc_unsorted[pc]=pc_unsorted.get(pc,0)+1 # unsorted → white border
            else:
                d=pc_profiles.setdefault(pc,{}); d[ann]=d.get(ann,0)+1
            beg,syls,end=params.parse_profile_class(pc)
            begends.add((beg,end)); sylset.add(syls)
        if not counts:
            # No word has a profile class, so there is nothing to draw. Say WHY:
            # profile_class_of_sense returns None until all three primitives are
            # set, so this is either an empty sentinel slice or words missing a
            # primitive — two very different problems that look identical on
            # screen (a blank full-screen page, since makenoboard draws an empty
            # spacer). Kent 2026-08-28.
            log.info("Task-2 board: no profile classes → blank board. "
                     "ps=%s sentinel-slice words=%d (a word counts only once "
                     "#C, C# AND syls are all set)", ps,
                     len(list(self.program.slices.senses(ps=ps,
                                                        profile=sentinel))))
            self.makenoboard()
            return
        self.boardtitle()
        leaderscroll=ui.ScrollingFrame(self.leaderboard)
        leaderscroll.grid(row=1,column=0)
        table=self.leaderboardtable=leaderscroll.content
        col_order=[('C','C'),('C','V'),('V','C'),('V','V')]
        cols=[be for be in col_order if be in begends] or sorted(begends)
        def _sylkey(x):
            try: return (0,int(x))
            except (ValueError,TypeError): return (1,str(x))
        rows=sorted(sylset,key=_sylkey)
        # The LAST-USED profile class, read directly — slices.profile()'s getter
        # masks it as the sentinel whenever a primitive check happens to be active
        # (common on open), which would always defeat "restore last-used" and drop
        # us onto the first cell. The Task-2 board is about classes, so read the
        # stored class itself.
        curpc=getattr(self.program.slices,'_S_profile_class',None)
        # Hierarchical headers: row 0 = initial (colspan over its finals), row 1
        # = final per column; data rows start at row 2. Indicates the 3-D slice.
        colmap={}; gc=1
        for beg in dict.fromkeys(b for (b,e) in cols): #initials in column order
            finals=[e for (b,e) in cols if b==beg]
            ui.Label(table,text=params.profile_class_initial_name(beg),
                    font='reportheader',row=0,column=gc,columnspan=len(finals),
                    sticky='s',padx=4)
            for end in finals:
                ui.Label(table,text=params.profile_class_final_name(end),
                        font='reportheader',row=1,column=gc,sticky='s',padx=4)
                colmap[(beg,end)]=gc; gc+=1
        ui.Label(table,text=_('Syls'),font='reportheader',row=1,column=0,
                sticky='se',padx=6)  # narrow header; no left-right scroll to spare
        for ri,syls in enumerate(rows):
            ui.Label(table,text=str(syls),
                    row=ri+2,column=0,sticky='e',padx=6)
            for (beg,end),col in colmap.items():
                pc=params.compose_profile_class(beg,syls,end)
                wc=counts.get(pc,0)
                if not wc:
                    continue #no words in this profile class; leave the cell blank
                unsorted_n=pc_unsorted.get(pc,0) # words with no sort value
                # Two indicators, same meaning as every sort board (ADR 0003):
                #   • WHITE BORDER  = there is UNSORTED material (like segmental
                #     'tosort'); those words are presented to sort on 'Sort!'.
                #   • per-profile '+' = that profile group is VERIFIED, read from the
                #     node's membership-keyed 'done'; its absence = to-verify.
                try:
                    # ps-free: see `_has_work` below and the
                    # syllable-sort-is-not-per-ps item.
                    done=set(status.node(cvt='σ',ps=prep_ps,profile=pc,
                                        check=ftype).get('done',[]))
                except Exception:
                    done=set()
                profs=sorted(pc_profiles.get(pc,{}).items(),
                            key=lambda kv:(-kv[1],str(kv[0])))
                if self.program.settings.showdetails:
                    lines=['{}{} ({})'.format(p,'+' if p in done else '',c)
                            for p,c in profs]
                else:
                    # Collapse the long tail of tiny (<3-example) profiles into two
                    # summary lines — verified (+) and not — so the cell stays
                    # legible without left-right scrolling. 'Show details' expands.
                    lines=['{}{} ({})'.format(p,'+' if p in done else '',c)
                            for p,c in profs if c>=3]
                    small_v=[p for p,c in profs if c<3 and p in done]
                    small_u=[p for p,c in profs if c<3 and p not in done]
                    if small_v:
                        lines.append(_('< 3 exs +({n})').format(n=len(small_v)))
                    if small_u:
                        lines.append(_('< 3 exs ({n})').format(n=len(small_u)))
                if unsorted_n: #show the to-sort count with the segmental [X] marker
                    lines.append(_('[X] {n} to sort').format(n=unsorted_n))
                tb=ui.Button(table,relief='flat',bd=0,
                        text='\n'.join(lines) or str(wc),
                        cmd=lambda m=pc:self.update_S_profile_class(m),
                        anchor='c',justify='center',padx=0,pady=0)
                if unsorted_n: #unsorted material → white border (cf. segmental tosort)
                    tb.configure(highlightthickness=3,
                                highlightbackground=tb.theme.white)
                self._cells[pc]=tb
                nunverified=sum(1 for p,_c in profs if p not in done)
                tip="{}\n{}".format(params.profile_class_prose(beg,syls,end),
                                    _("{n} words").format(n=wc))
                if unsorted_n:
                    tip+='\n'+_("Words to sort!")
                if nunverified:
                    tip+='\n'+_("{k} profiles to verify").format(k=nunverified)
                if not unsorted_n and not nunverified:
                    tip+='\n'+_("Sorted and verified!")
                ui.ToolTip(tb,tip)
                tb.grid(row=ri+2,column=col,ipadx=0,ipady=0,sticky='nesw')
        # Active cell: the LAST-USED class if it's on the board (preserved within a
        # session, and across restarts when the stored profile round-trips), else
        # the first class with WORK to do (unsorted words or unverified groups),
        # else the first (upper-left) cell. Never blindly default to upper-left.
        # _cells is inserted row-major (rows=syllable count, then columns), so
        # iteration order is the display order and the first entry is upper-left.
        def _has_work(pc):
            if pc_unsorted.get(pc,0):
                return True  # unsorted words
            try:
                # `SYLLABLE_PREP_PS`, not the live ps. A cvprofile is a fact
                # about the FORM, so its sorted/verified state carries no
                # category — reading it under one ps showed a class as
                # unfinished because the work had been recorded under
                # another (2026-09-30, the syllable-sort-is-not-per-ps item).
                n=status.node(cvt='σ',ps=prep_ps,profile=pc,check=ftype)
                g=set(n.get('groups',[])); d=set(n.get('done',[]))
                return bool(g) and not (g<=d)  # unverified groups
            except Exception:
                return False
        active=None
        if curpc in self._cells and _has_work(curpc):
            active=curpc                                   # last-used, still has work
        if active is None:
            active=next((pc for pc in self._cells if _has_work(pc)),None)  # first w/ work
        if active is None and curpc in self._cells:
            active=curpc                                   # last-used, all done: keep it
        if active is None and self._cells:
            active=next(iter(self._cells))                 # upper-left, last resort
        if active in self._cells:
            # Make the highlighted cell the CURRENT slice so 'Sort!' works IT — the
            # highlight and the working slice must not diverge (else Sort! would run
            # the stale last-used cell, not the one shown active).
            if getattr(self.program.slices,'_S_profile_class',None)!=active:
                self.program.slices.profile(active)
            self.activate_cell(self._cells[active])
        # REFLOW, or the whole board is invisible. leaderscroll is a
        # ScrollingFrame, which carries grid_propagate(0): its canvas is not
        # sized to the content until reflow, so every cell above is built,
        # gridded, and unseen. That is the stage 1 → 2 "freeze" — the task
        # window comes back mapped/viewable/state=normal with nothing on it and
        # nothing scheduled, which reads exactly like a hang (Kent 2026-08-28).
        # The glyph board already does this (updateglyphbuttons); this one never
        # did. SCHEDULED, never inline — I first wrote this as a direct
        # reflow() on the reasoning that runwindowcleanup had already
        # deiconified the task window, and that is wrong: the deiconify is only
        # QUEUED at this point, so the drain deadlocked. See
        # _reflow_board_soon.
        self._reflow_board_soon(leaderscroll)
    def update_S_profile_class(self,pc):
        """Click a profile-class cell → make that Beg+count+End the current 'S'
        slice (so its profile sort can be worked) and move the highlight."""
        self.program.slices.profile(pc)
        self.update_active_cell()
        self.updateprofile() # the "Looking at … words" line named the old class
        self.updatecvgroup()
    def makeprogresstable(self):
        def groupfn(x):
            for i in x:
                try:
                    int(i)
                    # log.info("Integer {} fine".format(i))
                except (ValueError, TypeError):
                    # log.info("Problem with integer {}".format(i))
                    if self.program.settings.showdetails:
                        return nn(x,oneperline=True) #if any noninteger, all.
            return len(x) #to show counts only
        def refresh(event=None):
            # log.info("refreshing status table")
            self.program.settings.storesettingsfile()
            self.program.task.tableiteration+=1
        self._cells={}
        self._active_cell=None
        self.boardtitle()
        # leaderheader=Frame(self.leaderboard) #someday, make this not scroll...
        # leaderheader.grid(row=1,column=0)
        leaderscroll=ui.ScrollingFrame(self.leaderboard)
        leaderscroll.grid(row=1,column=0)
        self.leaderboardtable=leaderscroll.content
        row=0
        #put in a footer for next profile/frame
        cvt=self.program.params.cvt()
        ps=self.program.slices.ps()
        max_visible_profile_length=20
        # Only profiles with actual DATA (confirmed/affirmed) — db.ps_profiles is
        # built from the plain …-x-cvprofile and now excludes empty/Invalid. Words
        # with no profile yet contribute no row (no empty/no-data rows).
        # ALL CATEGORIES TOGETHER (Kent 2026-12-02: "build the combined table now").
        # Segmental sorting with "All" pools every ps, so the table does too: one
        # row per profile with words in ANY category; a cell's groups are the union
        # over categories, verified only where every category holding the group has
        # it verified — the pools' own rule (pools.groups/done/tosort), so the table
        # and the sort agree. statusrows stands in for status[cvt][ps] below.
        allps=(cvt in ('C','V') and getattr(self.program,'sorting_all_ps',False))
        if allps:
            from backend.core import pools as _pools
            sdict=self.program.status.get(cvt,{}) if hasattr(
                                    self.program.status,'get') else {}
            pss=[p for p,v in sdict.items() if isinstance(v,dict)]
            _byprof={}
            for _ps in pss:
                for _prof,_chks in sdict[_ps].items():
                    if not isinstance(_chks,dict):
                        continue
                    for _c,_n in _chks.items():
                        if isinstance(_n,dict):
                            _byprof.setdefault(_prof,{}).setdefault(_c,[]).append(_n)
            statusrows={_prof:{_c:{'groups':_pools.groups(_ns),
                                   'done':_pools.done(_ns),
                                   'tosort':_pools.tosort(_ns),
                                   '_nodes':_ns}
                              for _c,_ns in _chks.items()}
                        for _prof,_chks in _byprof.items()}
            confirmed=set().union(*(self.program.db.ps_profiles.get(p,set())
                                    for p in pss)) if pss else set()
            allprofiles=sorted({p for _ps in pss
                                for p in self.program.slices.profiles(_ps)
                                if p in confirmed})
        else:
            pss=[ps]
            statusrows=self.program.status[cvt][ps]
            confirmed=self.program.db.ps_profiles.get(ps,set())
            allprofiles=[p for p in self.program.slices.profiles() if p in confirmed]
        profiles=[i for i in allprofiles if len(i)<=max_visible_profile_length] #just sort here
        if skipped:=set(allprofiles)-set(profiles):
            log.error(f"Skipped insanely long profiles: {skipped}")
        curprofile=self.program.slices.profile()
        curcheck=self.program.params.check()
        # log.info("self.program.toneframes: {}".format(self.program.toneframes))
        try:
            frames=list(self.program.toneframes[ps].keys())
        except KeyError:
            frames=list()
        allchecks=self.program.status.allcheckswdata()
        if allps: # columns from every category, not the page's alone
            allchecks=list(allchecks)+self.program.status._drop_foreign(
                                      [c for chks in statusrows.values()
                                       for c in chks
                                       if any(n.get('groups') or n.get('done')
                                              for n in chks[c]['_nodes'])])
        self.checks=list(dict.fromkeys(allchecks)) #could unsort slices priority
        # log.info("allchecks dicted: {}".format(allchecks))
        # The syllable-PREP checks (#_/_#/syls, sometimes stored with a '-slice'
        # suffix by older builds) belong to the 'S' task only. On a segmental/tone
        # board they don't apply — but a profile sorted for its syllable profile
        # carries those nodes WITH data, which would otherwise draw an all-empty
        # row of irrelevant columns here. Drop them from this board's columns.
        def _is_syl_prep(check):
            p=self.program.params
            return p.is_syllable_primitive_check(check) or \
                   p.is_syllable_primitive_check(str(check).rsplit('-',1)[0])
        if self.cvt!='σ':
            self.checks=[c for c in self.checks if not _is_syl_prep(c)]
        # log.info("allchecks dicted: {}".format(allchecks))
        if self.cvt != 'T': #don't resort tone frames
            self.checks.sort(key= lambda x:(len(x),x),reverse=True) #longest first
        # log.info("allchecks sorted: {}".format(allchecks))
        # MOST WORDS FIRST (Kent 2026-11-25: "keep populous groups together"),
        # replacing number-of-C/V-then-length; ties by length, then A–Z.
        def nwords(p):
            try:
                return sum(int(self.program.slices.get((p,_ps),0) or 0)
                           for _ps in pss)
            except (TypeError,ValueError):
                return 0
        profiles.sort(key=lambda x:(-nwords(x),len(x),x))
        self.profiles=['colheader']+profiles+['next']
        ungroups=0
        unsorted_icon='[X]'
        dont_show=['NA']
        def hasboarddata(node):
            """True if this profile has real sorted/verified data in a check that
            this board actually SHOWS (self.checks) — a non-NA group or a verified
            ('done') group. Checks not on this board (e.g. leftover syllable-prep
            nodes on a segmental board) don't count, so a profile that's only been
            syllable-sorted doesn't draw an all-empty row of irrelevant columns."""
            return any(isinstance(node.get(c),dict) and (
                        [i for i in node[c].get('done',[]) if i not in dont_show]
                        or [i for i in node[c].get('groups',[]) if i not in dont_show])
                    for c in self.checks)
        if self.program.settings.showdetails:
            verified=_("verified")
            unsorted=_("unsorted")
            # t='+ = {} \n! = {}'.format(tv,tu)
            t=f"+ = {verified} \n{unsorted_icon} = {unsorted}"
            h=ui.Label(self.leaderboardtable,text=t,font='small')
            h.grid(row=row,column=0,sticky='e')
            h.bind('<ButtonRelease-1>', refresh)
            htip=_("Refresh table, \nsave settings")
            th=ui.ToolTip(h,htip)
        r=list(statusrows)
        # log.info("Table rows possible: {}".format(r))
        # log.info("Table columns possible: {}".format(allchecks))
        # log.info("toneframes possible: {}".format(frames))
        for profile in self.profiles: #keep this for later updates
            column=0
            if profile in ['colheader','next']+list(statusrows.keys()):
                """header first"""
                if profile in statusrows:
                    node=statusrows[profile]
                    # No empty rows, ever: skip a profile with no real data (only
                    # NA / to-sort placeholders → blank cells). Once it has a real
                    # group it shows. (Matches longstanding segment behaviour.)
                    if node == {} or not hasboarddata(node):
                        continue
                    #Make row header
                    # THE COUNT IS NOT A DETAIL. It was gated on
                    # `showdetails`, so the row said `CVCV` in one mode and
                    # `CVCV (51)` in the other — Kent, 2026-09-17: "I can't
                    # recall if this was intentional, but I don't like it.
                    # this should always appear." How many words a profile
                    # has is the first thing you need to read the row at
                    # all; `showdetails` is for swapping counts for group
                    # NAMES inside the cells, which is a different question.
                    t=profile
                    try:
                        _pbs=self.program.profiles.profilesbysense
                        _n=[len(_pbs[_ps][profile]) for _ps in pss
                            if profile in (_pbs.get(_ps) or {})]
                        if not _n:
                            raise KeyError(profile)
                        t+=(f" ({sum(_n)})")
                    except (KeyError,TypeError) as e:
                        # A profile with no sense list yet: show the bare
                        # name rather than losing the row.
                        log.info("no word count for profile %s: %s",profile,e)
                    h=ui.Label(self.leaderboardtable,text=t,
                                row=row,
                                column=column,
                                sticky='e',
                                padx=10)
                    if profile == curprofile and curcheck is None:
                        h.config(background=h.theme.activebackground) #highlight
                        tip=_("Current profile \n(no check set)")
                        ttb=ui.ToolTip(h,tip)
                elif profile == 'next': # end of row headers
                    brh=ui.Button(self.leaderboardtable,text=_(profile),
                            font='reportheader',
                            relief='flat',cmd=self.program.settings.setprofile)
                    brh.grid(row=row,column=column,sticky='e')
                    brht=ui.ToolTip(brh,_("Go to the next syllable profile"))
                """then checks"""
                for check in self.checks+['next']:
                    column+=1
                    if profile == 'colheader':
                        if check == 'next': # end of column headers
                            # log.info("todo: {}".format(self.program.status.checks(todo=True)))
                            # log.info("tosort: {}".format(self.program.status.checks(tosort=True)))
                            # log.info("toverify: {}".format(self.program.status.checks(toverify=True)))
                            # log.info("tojoin: {}".format(self.program.status.checks(tojoin=True)))
                            if cvt == 'T' and not (
                                    self.program.status.checks(todo=True)
                                                    ):
                                cmd=self.program.task.addframe
                            else:
                                cmd=lambda todo=True:self.program.settings.setcheck(
                                                                    todo=todo)
                            bch=ui.Button(self.leaderboardtable,text=_(check),
                                        relief='flat',
                                        cmd=cmd,
                                        font='reportheader',
                                        row=row,column=column,sticky='s')
                            bcht=ui.ToolTip(bch,_("Go to the next check"))
                        else:
                            l=ui.Label(self.leaderboardtable,
                                    text=rx.linebreakwords(check),
                                    font='reportheader',
                                    row=row,column=column,sticky='s',ipadx=5)
                            l.bind('<ButtonRelease-1>',
                                        self.program.ui_settings.getcvt)
                    elif profile == 'next':
                        continue
                    elif (check in statusrows.get(profile,{}) if allps else
                            check in self.program.status.checks(cvt=cvt,ps=ps,
                                                            profile=profile)):
                        node=(statusrows[profile][check] if allps else
                              self.program.status.node(cvt=cvt,ps=ps,
                                                        profile=profile,
                                                        check=check))
                        if len(node['done']) > len(node['groups']):
                            ungroups+=1
                        #At this point, these should be there
                        done=[i for i in node['done'] if i not in dont_show]
                        total=[i for i in node['groups'] if i not in dont_show]
                        tosort=node['tosort']
                        totalwverified=[]
                        nunverified=len(set(total)-set(done))
                        for g in total:
                            if g in done:
                                g+='+' #these should be strings
                                # g='?'+g #these should be strings
                                # g='<'+g+'>' #these should be strings
                            totalwverified+=[g]
                        donenum=groupfn(done)
                        totalnum=groupfn(total)
                        # Kent 2026-07-13 (the invisible-wh incident): a bare
                        # count reads as "done" while silently including
                        # unverified groups or undistinguished pairs — both of
                        # which block groups from ever becoming letters. Mark
                        # the aggregate: '+' = every group verified;
                        # '✓' = and every pair distinguished (macrosort-
                        # eligible); bare number = something's unverified.
                        pend=None
                        if total and not nunverified:
                            try:
                                pend=(_pools.pending_distinctions(node['_nodes'])
                                      if allps else
                                      self.program.status.pending_distinctions(
                                      cvt=cvt,ps=ps,profile=profile,check=check))
                            except Exception:
                                pend=None
                        if (not totalnum and
                                tosort and
                                self.program.settings.showdetails): #these should go together
                            donenum=unsorted_icon #don't say '0'
                        elif not totalnum and tosort:
                            donenum=''
                        elif (not self.program.settings.showdetails or
                            (type(totalnum) is int and type(donenum) is int)):
                            # donenum='{}/{}'.format(donenum,totalnum)
                            donenum=totalnum
                            if totalnum and not nunverified:
                                donenum='{}{}'.format(totalnum,
                                    '✓' if pend is not None and not pend
                                    else '+')
                        else:
                            donenum=nn(totalwverified,oneperline=True)
                        if (tosort and totalnum and self.program.settings.showdetails):
                            donenum=str(donenum)+'\n'+unsorted_icon
                        tb=ui.Button(self.leaderboardtable,
                                relief='flat',
                                bd=0, #border
                                text=donenum,
                                cmd=lambda p=profile,
                                f=check:self.updateprofilencheck(profile=p, check=f),
                                anchor='c',
                                padx=0,pady=0
                                )
                        self._cells[(profile,check)]=tb
                        tips=[]
                        if tosort:
                            tips.extend([_("Words to sort!")])
                            if not self.program.settings.showdetails:
                                tb.configure(highlightthickness=3)
                                tb.configure(highlightbackground=tb.theme.white)
                        if nunverified:
                            tips.extend([(_("{count} groups to verify!")
                                        ).format(count=nunverified)])
                        if pend:
                            tips.extend([(_("{count} group pair(s) to compare "
                                        "(same or different?)")
                                        ).format(count=len(pend))])
                        if not tips:
                            tips.extend([_("Sorted, verified and "
                                           "distinguished!")])
                        tip='\n'.join(tips)
                        tb.grid(row=row,column=column,ipadx=0,ipady=0,
                                                                sticky='nesw')
                        ttb=ui.ToolTip(tb,tip)
            row+=1
        # if profile == curprofile and check == curcheck:
        # The current profile may have no row yet (no real data → not listed),
        # so its cell can be absent; only highlight when it exists.
        curcell=self._cells.get((curprofile,curcheck))
        if curcell:
            self.activate_cell(curcell)
        self._pool_cells=[] #the old table's cells are gone
        self._highlight_pool() #its pool's cells too, when sorting by groups
        # self.labels['profile']['textvariable'].trace_add("write", self.update_active_cell)
        # self.labels['check']['textvariable'].trace_add("write", self.update_active_cell)
        if ungroups > 0:
            log.error(_("You have more groups verified than there are, in {count} "
                        "cells").format(count=ungroups))
        # Reflow, or none of the above is visible — see makeSyllableprogresstable.
        # (The commented-out self.frame.update() below was an earlier, blunter
        # attempt at the same thing.)
        self._reflow_board_soon(leaderscroll)
        # self.frame.update()
    def __init__(self, parent, program, **kwargs):
        # log.info("Remaking status frame")
        self.setopts()
        self.irow=0 #frame internal rows
        self.parent=parent
        self.program=program
        # self.task=program.task #this is the window that called it; task or chooser
        self.mainrelief=kwargs.pop('relief',None) #not for frame
        self.labels={} #make a place to store these
        self.sentences={} #prose lines whose text between fields can change
        kwargs['padx']=25
        kwargs['gridwait']=True
        super(StatusFrame, self).__init__(parent, **kwargs)
        self.makeui()
    def makesliceattrs(self):
        if not isinstance(self.program.task,WordCollection):
            self.cvt=self.program.params.cvt()
            self.ps=self.program.slices.ps()
            self.profile=self.program.slices.profile()
            self.check=self.program.params.check()
            self.checks=self.program.status.checks()
    def makeui(self):
        self.makeproseframe()
        self.interfacelangline()
        self.analangline()
        # if isinstance(self.task,Segments) and not isinstance(self.task,TranscribeCV):
        if not self.program.task or self.is_descendant_of(self.program.taskchooser):
            return
        self.glosslangline()
        # TWO REASONS TO DRAW THIS LINE, and they are different reasons
        # (plan 1 of the second-form flags audit, 2026-09-29):
        #   `whole_word_checks` — the task lets the user choose WHICH form to
        #       work on, and the field is what makes a pl/imp choice exist.
        #       Word collection and the syllable sort. `<unset>` is fine.
        #   `uses_second_forms` — the task FAILS without the field. Parse.
        # It used to be one flag on `Segments`, so every segmental task drew
        # a line for a setting it never read: eleven task families showing
        # it, two needing it.
        # THE WORD CHECK COMES FIRST, and the field line explains it: "you
        # can also work on ‘Plural’ forms, and that field is where they
        # live." Only `whole_word_checks` draws it — Parse pins `lc` on
        # purpose (lexicon.py, `Parse.__init__`), so offering it a choice
        # would be offering one that cannot be taken.
        if getattr(self.program.task,'whole_word_checks',False):
            self.wordcheckline()
        if (getattr(self.program.task,'whole_word_checks',False)
                or getattr(self.program.task,'uses_second_forms',False)):
            self.fieldsline()
        if (hasattr(self.program, 'slices') and
                not getattr(self.program.task,'do_not_show_slices')):
                # isinstance(self.task,(TaskChooser,
                #                             Parse,
                #                             TranscribeCV,
                #                             WordCollection))
                # ):
            self.makesliceattrs()
            # above "Looking at…", which it changes the meaning of (Kent 2026-11-25)
            if (getattr(self.program.task,'show_buttoncolumnsline')
                    and self.program.params.cvt() in ('C','V')):
                self.sortpooledline()
            if getattr(self.program.task,'multislice_max'):
            # if isinstance(self.task,Multislice): #any cvt
                self.maxes()
            else:
                self.sliceline()
            if getattr(self.program.task,'multicheck_scope'):
            # isinstance(self.task,Multicheck): #segments only
                self.multicheckscope()
            elif not getattr(self.program.task,'do_not_show_cvt'):
                # not (isinstance(self.task,ReportCitationT) or
                #         isinstance(self.task,JoinUFgroups)
                #         ):
                self.cvtline()
            if getattr(self.program.task,'show_buttoncolumnsline'):
                # isinstance(self.task,Sort) and not isinstance(self.task,Transcribe):
                self.buttoncolumnsline()
                if self.program.params.cvt()=='σ': # syllable prep: slice size matters
                    self.maxsliceline()
        if getattr(self.program.task,'show_parser_ui'):
            self.parserlevels()
            self.sensetodo()
        self.maybeboard()
        self.finalbuttons()

    def update_all_labels(self):
        """Update all reactive StringVar labels in the status frame."""
        self.updateinterfacelang()
        self.updateanalang()
        self.updateglosslangs()
        self.updatefields()
        # AFTER `updatefields`, and that order is the point: NAMING A SECOND
        # FORM FIELD MAKES ITS WORD CHECK EXIST, and Kent, 2026-09-29, wants
        # the user to "define a second form field, then immediately select
        # the check for it". The chooser's OPTIONS need no help — a callable
        # `options` is re-read on every open (`composites.choice_field`,
        # `rebuild=True`) — but a RENAME also changes the name of the check
        # already selected, and the label would otherwise go on advertising
        # a field nobody has.
        self.updatewordcheck()
        self.updateprofile()
        self.updateps()
        self.updatecvt()
        self.updatetoneframe()
        self.updatetonegroup()
        self.updatecvcheck()
        self.updatecvgroup()
        self.updatebuttoncolumns()
        self.updatesortpooled()
        self.updatemaxslice()
        self.updatemaxprofiles()
        self.updatemaxpss()
        self.updatemulticheckscope()
        self.updateparserasklevel()
        self.updateparserautolevel()
        self.updatesensetodo()
        # self.maybeboard()
        # self.redofinalbuttons()

class TaskDressing(HasMenus,ui.Window):
    """This Class covers elements that belong to (or should be available to)
    all tasks, e.g., menus and button appearance."""
    taskicon = 'icon'
    tasktitle = None
    def _taskchooserbutton(self):
        if self.is_chooser and not self.showreports:
            if self.datacollection:
                text=_("Analyze & Decide")
            else:
                text=_("Collect Data")
        elif self.is_report:
            text=_("Reports")
            self.program.taskchooser.showreports=True
        else:
            text=_("Tasks")
        if hasattr(self,'chooserbutton'):
            self.chooserbutton.destroy()
        self.chooserbutton=ui.Button(self.outsideframe,text=text,
                                    font='small',
                                    cmd=self.program.taskchooser.gettask,
                                    row=0,column=2,
                                    sticky='ne')
    def _build_chooser_tabs(self,makeoptions_fn,maketask_fn):
        """Build the three-tab notebook for task selection."""
        self._makeoptions_fn=makeoptions_fn
        self._maketask_fn=maketask_fn
        self.notebook=ui.Notebook(self.frame,column=1,row=1,pady=(25,0))
        self.tab_datacollection=ui.Frame(self.notebook)
        self.tab_analysis=ui.Frame(self.notebook)
        self.tab_reports=ui.Frame(self.notebook)
        self.notebook.add(self.tab_datacollection,text=_("Data Collection"))
        self.notebook.add(self.tab_analysis,text=_("Analysis & Decisions"))
        self.notebook.add(self.tab_reports,text=_("Reports"))
        self.notebook.bind('<<NotebookTabChanged>>',self._on_chooser_tab_changed)
        style = ui.Style(theme=self.theme)
        style.configure('TNotebook.Tab', font=self.theme.fonts['default'])
        style.apply_theme('TNotebook.Tab')
        style.apply_theme('TNotebook')
        style.map("TNotebook.Tab", background=[("active", self.theme.activebackground)])
        style.map("TNotebook.Tab", padding=[("selected", (50,5))])
        style.map("TNotebook.Tab", font=[("selected", self.theme.fonts['title'])])
        self._populate_chooser_tabs()
    def _populate_chooser_tabs(self):
        """Repopulate all three tab frames with current task buttons."""
        for frame,category in [
            (self.tab_datacollection,'datacollection'),
            (self.tab_analysis,'analysis'),
            (self.tab_reports,'reports'),
        ]:
            self._populate_chooser_tab(frame,category)
    def _populate_chooser_tab(self,frame,category):
        for child in frame.winfo_children():
            child.destroy()
        tasktuples=self._makeoptions_fn(category)
        # buttons per row. optionlist_maxi is the last INDEX, not the count, so
        # `== 3` means FOUR items → a 2×2 grid rather than 3+1. The old
        # `elif optionlist_maxi > 9: bpr=3` was dead — bpr is already 3 — so it
        # is gone; it read as though 11+ items were a special case.
        optionlist_maxi=len(tasktuples)-1
        bpr=2 if optionlist_maxi == 3 else 3
        columnspan=1
        for n,o in enumerate(tasktuples):
            if n == optionlist_maxi and int(n/bpr):
                columnspan=bpr-n%bpr #*.02125
            # WRAPLENGTH (Kent 2026-07-28, twice: labels wrapping after 3-4
            # letters inside a wide button). This read winfo_width() — the root's
            # CURRENT width, which is 1 until the root is mapped, and these tabs
            # are populated before that. int(1*scale*.8/3) is 0-1px, so Tk broke
            # the label at every word. Use the real window width only when it has
            # one, else the screen, as everywhere else in this file (l.83, 138,
            # 2782, 3616). Also dropped *theme.scale: winfo_* are already pixels,
            # and scaling a pixel width by the FONT scale wrapped later than the
            # column is wide on a scaled display.
            # THE WIDTH OF THIS WINDOW, NOT OF THE HIDDEN ROOT. Kent's
            # screenshot 2026-09-02 settled this: labels broke MID-WORD —
            # "Ajou/ter", "Enre/gistr/er", "sylla/bes" — so the wraplength was
            # narrower than one word, ~4-5 characters, ~50px. Working back
            # through int(avail*.8/bpr) puts avail at about 200, and 200 is
            # TK'S DEFAULT ROOT GEOMETRY: every real window in this app is a
            # Toplevel, so tk_root has no children, never grows past 200x200,
            # and reports 200 forever. The old `avail < 100` guard catches only
            # the UNMAPPED root (which reports 1) and sails straight past that.
            #   `self` is the chooser window itself, which is the thing these
            # buttons are actually laid out in — so ask it. The threshold is
            # well above Tk's default: no real chooser window is 400px wide, so
            # anything smaller is a default or a stale/withdrawn read, not a
            # measurement (this method runs from gettask, which withdraws the
            # window before rebuilding).
            avail=self.winfo_width()
            if avail < 400:
                try:
                    avail=self.workarea()[0]
                except Exception:
                    avail=self.winfo_screenwidth()
            screen_wrap=avail*.8
            # sticky='nesw' (kept, per Kent 2026-07-28: content-sized buttons
            # looked ugly). The columns below are weight=1 + uniform, so this
            # fills each button to an equal third of the window — deliberate; the
            # wraplength fix above is what stopped the labels wrapping after a few
            # letters inside all that width.
            b=ui.Button(frame,
                        text=o[1],
                        command=lambda t=o[0]:self._maketask_fn(t),
                        column=n%bpr,
                        row=int(n/bpr),
                        compound='top',
                        image=o[2],
                        # × columnspan: the LAST button spans the rest of its
                        # row (see above), so a 1-cell wraplength on a 3-cell
                        # button wrapped its text at a third of its own width
                        # and left the remainder empty — text in a narrow strip
                        # with a large gap to the cell edge (Kent 2026-09-02).
                        # columnspan is 1 for every other button, so this is the
                        # same number as before everywhere else.
                        wraplength=int(screen_wrap*columnspan/bpr),
                        anchor='n',
                        sticky='nesw',
                        norender=True,
                        columnspan=columnspan
                        )
            # DIAG chooser_button_xpad: labels wrapping after 3-4 letters with
            # massive space to the cell edge (Kent 2026-09-02, "it isn't cell
            # width driving the wrap, except through padx"). Reading the code
            # gives two candidate mechanisms and cannot separate them: the
            # wraplength we ASK for here (avail*.8/bpr) versus what Label.wrap()
            # may reduce it to (min(wraplength,maxwidth), and availablexy floors
            # maxwidth at MIN_AVAILABLE=200 after _measure_siblings counts the
            # OTHER COLUMNS' buttons as consumers of this button's width). So
            # print the numbers for the first button of each tab, once, the way
            # DIAG-rowheight settled the button height rather than arguing about
            # it. `avail` is named too: the winfo_width()-or-screen choice above
            # is the other place a small number can come from.
            if not n:
                try:
                    log.info("DIAG-chooser-xpad %s: asked wraplength=%s | live=%s"
                            " | avail=%s (root w=%s) | bpr=%s | maxwidth=%s"
                            " | padx=%s ipadx=%s | font=%s size=%s | req w=%s",
                            category,int(screen_wrap/bpr),b.cget('wraplength'),
                            int(avail),self.program.tk_root.winfo_width(),bpr,
                            getattr(b,'maxwidth','(unset — wrap() never ran)'),
                            b.cget('padx'),getattr(b,'ipadx','?'),
                            b.cget('font'),self.theme.fonts['default']['size'],
                            b.winfo_reqwidth())
                except Exception as e:
                    log.info("DIAG-chooser-xpad failed: %s",e)
            try:
                ui.ToolTip(b, o[0].tooltip(None))
            except AttributeError:
                log.info(_("Task {task} doesn\u2019t seem to have a tooltip.").format(task=o[0]))
        for c in range(bpr):
            frame.grid_columnconfigure(c, weight=1, uniform=category+str(c))
        # THE REAL WIDTH, WHEN IT EXISTS. Everything above only sets a starting
        # wraplength from a predicted width; this keeps it matched to the tab
        # frame the buttons are actually in, on every resize. It also handles the
        # last button's columnspan (read from its own grid_info) and its
        # compound='top' image (no text-width cost, so not subtracted). See
        # ui.wrap_to_container for why predicting was hopeless here.
        ui.wrap_to_container(frame,cols=bpr,
                            reserve=int(16*getattr(self.theme,'scale',1) or 16))
    def _select_chooser_tab(self,tab_name):
        tab_map={
            'datacollection':self.tab_datacollection,
            'analysis':self.tab_analysis,
            'reports':self.tab_reports,
        }
        if tab_name in tab_map:
            self.notebook.select(tab_map[tab_name])
    def _on_chooser_tab_changed(self,event=None):
        tab=self.notebook.select()
        task=self.task
        if tab == str(self.tab_datacollection):
            task.datacollection=True
            task.showreports=False
            task.showingreports=False
        elif tab == str(self.tab_analysis):
            task.datacollection=False
            task.showreports=False
            task.showingreports=False
        elif tab == str(self.tab_reports):
            task.datacollection=False
            task.showreports=False
            task.showingreports=True
    def shutdowntask(self):
        self.program.task=self # in case this hasn't been set yet
        self.withdraw()
        self.program.taskchooser.gettask()
    def mainlabelrelief(self,relief=None,refresh=False,event=None):
        #set None to make this a label instead of button:
        reliefs=["raised", "groove", "sunken", "ridge", "flat"]
        if self.mainrelief and self.mainrelief in reliefs:
            self.program.taskchooser.mainreliefnext=\
            self.program.task.mainreliefnext=\
            self.mainreliefnext=reliefs[(reliefs.index(self.mainrelief)+1
                                                            )%len(reliefs)]
        log.info(_("setting button relief to {relief}, with refresh={refresh}").format(relief=relief,
                                                                    refresh=refresh))
        # None "raised" "groove" "sunken" "ridge" "flat"
        self.status.mainrelief=\
        self.program.taskchooser.mainrelief=\
        self.program.task.mainrelief=\
        self.mainrelief=relief
    def _showbuttons(self,event=None):
        todo=getattr(self,'mainreliefnext','flat')
        self.mainlabelrelief(relief=todo,refresh=True)
        self.program.mainwindow.status.makeui()
        self.setcontext()
    def _hidebuttons(self,event=None):
        self.mainlabelrelief(relief=None,refresh=True)
        self.program.mainwindow.status.makeui()
        self.setcontext()
    def correlatemenus(self):
        """I don't think I want this. Rather, menus must always be asked for."""
        log.info(_("Menus: {menu}; {chooser_menu} (chooser)").format(menu=self.menu,chooser_menu=self.program.taskchooser.menu))
        if hasattr(self,'task'):
            log.info(_("Menus: {menu}; {task_menu} (task)").format(menu=self.menu,task_menu=self.task.menu))
        if self.menu != self.program.taskchooser.menu: #for tasks
            if self.menu:
                self._removemenus()
            else:
                self._setmenus()
        elif hasattr(self,'task') and self.menu != self.task.menu: #for chooser
            if self.menu:
                self._removemenus()
            else:
                self._setmenus()
    def setfontsdefault(self):
        self.theme.setfonts()
        self.fontthemesmall=False
        if hasattr(self,'context'): #don't do this before ContextMenu is there
            self.setcontext()
            self.tableiteration+=1
    def setfontssmaller(self):
        self.theme.setfonts(fonttheme='smaller')
        self.fontthemesmall=True
        self.setcontext()
        self.tableiteration+=1
    def _hidedetails(self):
        # log.info("Hiding group names")
        self.program.settings.set('showdetails', False, refresh=True)
        self.program.mainwindow.status.maybeboard()
        self.setcontext()
    def _showdetails(self):
        # log.info("Showing group names")
        self.program.settings.set('showdetails', True, refresh=True)
        self.program.mainwindow.status.maybeboard()
        self.setcontext()
    def setcontext(self):
        if self.exitFlag.istrue() or not self.winfo_exists():
            return
        self.context.menuinit() #This is a ContextMenu() method
        if self.program.me:
            self.context.menuitem(_("Change to another Database (Restart)"),
                            self.program.taskchooser.changedatabase)
        if getattr(self.program,'lexicon_filename',None):
            # sorting a text's words (Transcribe Texts' "Sort this text’s words")
            self.context.menuitem(_("Back to the main lexicon"),
                            lambda event=None: self.program.use_lexicon(None))
        if 'git' in self.program.data_repo:
            self.context.menuitem(_("Share data to USB"),
                                self.program.data_repo['git'].share)
        if not hasattr(self,'menu') or not self.menu:
            self.context.menuitem(_("Show Menus"),self._setmenus)
        else:
            self.context.menuitem(_("Hide Menus"),self._removemenus)
        if hasattr(self.program.taskchooser,'mainrelief') and not self.program.taskchooser.mainrelief:
            self.context.menuitem(_("Show Buttons"), self._showbuttons)
        else:
            self.context.menuitem(_("Hide Buttons"), self._hidebuttons)
        if hasattr(self,'fontthemesmall') and not self.fontthemesmall:
            self.context.menuitem(_("Smaller Fonts"),self.setfontssmaller)
        else:
            self.context.menuitem(_("Larger Fonts"),self.setfontsdefault)
        if getattr(self.program.settings, 'showdetails'):
            self.context.menuitem(_("Hide details"),self._hidedetails)
        else:
            self.context.menuitem(_("Show details"),self._showdetails)
        # Invite the task's mixin chain to add task-specific items.
        task = getattr(self, 'task', None)
        if task is not None and task is not self:
            task.setcontext()
    def _tasktitle(self):
        # marked when the texts' word lexicon is open (Kent, 2026-11-20)
        from tasks.base import title_for_lexicon
        if callable(self.task.tasktitle):
            title=self.task.tasktitle()
        elif self.task.tasktitle:
            title=_(self.task.tasktitle)
        else:
            title=_("Unnamed {name} Task ({type})").format(
                                name=self.program.name,
                                type=type(self.task).__name__)
        return title_for_lexicon(title,self.program)
    def maketitle(self):
        title=_("{name} Dictionary and Orthography Checker: {task}").format(
                                            name=self.program.name,task=self._tasktitle())
        if self.program.theme.name != 'greygreen':
            log.info(_("Using theme ‘{theme}’ on {task}.").format(theme=self.program.theme.name,
                                                        task=self._tasktitle()))
            title+=f' ({self.program.theme.name})'
        self.title(title)
        if self is not self.program.taskchooser.ui:
            t=ui.Label(self.frame, font='title',
                text=self._tasktitle(),
                row=0, column=0, columnspan=2)
            tasks=_("Tasks")
            t.tt=ui.ToolTip(t,text=_("click on the task you want to do"))
            # t.bind("<Button-1>",self.program.taskchooser.gettask)
    def fullscreen(self):
        w, h = self.parent.winfo_screenwidth(), self.parent.winfo_screenheight()
        self.parent.geometry("%dx%d+0+0" % (w, h))
    def quarterscreen(self):
        w, h = self.parent.winfo_screenwidth(), self.parent.winfo_screenheight()
        w=w/2
        h=h/2
        self.parent.geometry("%dx%d+0+0" % (w, h))
    def inherittaskattrs(self):
        for attr in ['file',
                    'mainrelief',
                    'fontthemesmall',
                    'buttoncolumns',
                    'showdetails'
                    ]:
            if hasattr(self.parent,attr):
                setattr(self,attr,getattr(self.parent,attr))
        # Make these directly available:
        for attr in [
                    'glosslangs',
                    'buttoncolumns',
                    ]:
            if hasattr(self.program.settings,attr):
                setattr(self,attr,getattr(self.program.settings,attr))
            else:
                log.info(_("Didn’t find {attr} in {settings}").format(attr=attr,settings=self.program.settings))
        # #For convenience:
        # self.analang=self.program.params.analang()
    def on_quit(self,**kwargs):
        # if hasattr(self, 'makestatusframe_after_id'):
        #     self.after_cancel(self.makestatusframe_after_id)
        if self.program.mainwindow is self:
            self.program.mainwindow=None #don't leave reference lying around
        super().on_quit(**kwargs)    
    def i_am_mainwindow(self):
        # make an object reference, and a quick boolean:
        # no problem if self.program.mainwindow doesn't exist yet
        try:
            assert self is not self.program.mainwindow
            self.program.mainwindow.ismainwindow=False #keep only one of these
            self.program.mainwindow.withdraw() #until destroyed
        except Exception:
            pass
        self.program.mainwindow=self
        self.program.mainwindow.ismainwindow=True 
    def makestatusframe(self,dict=None):
        if self.program.taskchooser.donew['collectionlc']:
            self.makeeverythingok()
        if self.exitFlag.istrue():
            return
        # state() too: a webview window answers winfo_viewable() from its
        # layout, so a task window built withdrawn read viewable and the
        # deiconify below SHOWED it, behind the syllable-profile offer that
        # was meant to come first (Kent 2026-11-13: "the trust dialog should
        # be a gateway to the other").
        hidewhileworking=(self.winfo_viewable()
                          and self.state()!='withdrawn')
        status=StatusFrame(self.frame, self.program,
                            relief=self.mainrelief,
                            row=1, column=0, sticky='nw')
        if hidewhileworking:
            self.withdraw()
        if hasattr(self,'status') and self.status.winfo_exists():
            self.status.destroy()
        self.status=status
        self.status.dogrid()
        if hidewhileworking:
            self.deiconify()
        self.program.settings.storesettingsfile()
        log.info(_("{type} StatusFrame created").format(type=type(self)))
    def assure_second_forms(self, then=None):
        """Forward to the settings pane, which owns the field widgets.

        THE WINDOW IS WHAT BACKEND CODE CAN REACH. `self.ui` is this window
        (`task.ui`), and the method that opens the field lives on the
        StatusFrame, because that is what holds `self.labels` — so
        `self.ui.assure_second_forms` was an AttributeError at the one call
        site that needed it (Kent, 2026-09-17, from `runcheck`).

        No pane, or a pane that has been replaced, means there is no field to
        open: say so and let the caller proceed rather than blocking work on
        a widget that does not exist."""
        status=getattr(self,'status',None)
        fn=getattr(status,'assure_second_forms',None)
        try:
            alive=bool(fn) and status.winfo_exists()
        except Exception:
            alive=False
        if not alive:
            log.info("no settings pane to open a second form field on; "
                     "continuing without it")
            return True
        return fn(then=then)
    def getparserlevels(self,event=None):
        try:
            levels=self.parser.levels()
            levels=[(k,levels[k]) for k in levels]
            levels.sort(key=lambda x:x[0],reverse=True)
            return levels
        except AttributeError as e:
            log.info(_("Evidently there isn’t a parser running ({error})").format(error=e))
            return
    def getparserasklevel(self,event=None):
        log.info(_("Asking for parserasklevel..."))
        levels=self.getparserlevels()
        if not levels:
            return
        _option_dialog(self,
                       title=_('Select Parser Ask Level'),
                       text=_('What level of parsing match do you want '
                              'the parser to confirm with you?'),
                       optionlist=levels,
                       command=self.program.settings.setparserasklevel)
    def getparserautolevel(self,event=None):
        log.info(_("Asking for parserautolevel..."))
        levels=self.getparserlevels()
        if not levels:
            return
        _option_dialog(self,
                       title=_('Select Parser Auto Level'),
                       text=_('What level of parsing match do you want '
                              'the parser to do automatically?'),
                       optionlist=levels,
                       command=self.program.settings.setparserautolevel)
    def setsensetodo(self,choice,window=None):  # None: set in place, no dialog
        # SET THESE ON THE TASK, NOT ON THE WINDOW. Both readers look at the
        # task — `getword` tests `getattr(self,'sensetodo',None)`
        # (lexicon.py:1352) and `sensetodovalue` tests
        # `self.program.task.sensetodo` — and the task OWNS the
        # attribute rather than borrowing it: `initsensetodo`
        # (lexicon.py:1921-1932) treats it as a one-shot token and does
        # `self.sensetodo=None` on the task while the to-do list is being
        # built, i.e. before the user picks anything.
        #   From that moment the task has its own `None`, so ordinary
        # attribute lookup finds it and the TaskWindow.__getattr__ bridge to
        # this window is never consulted. Writing `self.sensetodo` here was
        # therefore invisible to everything that reads it: `getword` fell
        # through to its silent `elif not self.entries:` branch, killed the
        # word frame and returned — the task page came back with no word on it
        # (Kent, 2026-09-09: "the sense was selected as expected, but result
        # is same Task window, without the sense visible") — and the status
        # label kept saying "Parsing all words".
        #   The bridge only covers attributes the task does NOT define. An
        # attribute either side assigns is not shared state, and this one is
        # assigned on both.
        task = getattr(self, 'task', self)
        task.sense=task.sensetodo=choice
        self.program.mainwindow.status.updatesensetodo()
        if window:
            window.destroy()
        if isinstance(task, WordCollection):
            # WITHDRAW AND REBUILD INSIDE A WAIT, never by hand. A bare
            # `self.withdraw()` here hid this window and nothing revealed it
            # again: getword() → dowordframe() builds the word frame INTO this
            # window, so the page ended up fully built and permanently
            # invisible — `content=True state=withdrawn`, reported 25s later as
            # NO WINDOW (Kent, Add and Parse Words with Audio → pick a word →
            # pick a sense letter → nothing; traced 2026-09-09 by the withdraw
            # logging in Toplevel.withdraw, which named this line).
            #   `waiting(thenshow=True)` is the codebase's existing answer and
            # is used correctly at several sites: entering withdraws and covers
            # the screen with the wait dialog, leaving deiconifies. So the
            # window is never mapped-and-empty AND never left hidden — the two
            # failures this area keeps alternating between. See
            # the fullscreen-with-only-Quit item, whose rule this follows.
            with self.waiting(_("Getting that word ready..."),thenshow=True):
                task.getword()
    def getsensetodobyletter(self,choice,window,event=None):
        window.on_quit()
        msg=_("Preparing to ask for a sense...")
        log.info(msg)
        senses=self.program.db.senses
        list=[(k,k.formatted(self.analang,self.glosslangs))
                for k in senses
                if k.unformatted(self.analang,self.glosslangs
                                ).startswith(choice)]
        list.sort(key=lambda x:x[1])
        w=_option_dialog(self,
                         title=_('Select Lexical Item'),
                         text=_('What sense do you want to work with?'),
                         optionlist=list,
                         command=self.setsensetodo)
        w.lift()
    def getsensetodo(self,event=None):
        msg=_("Preparing to ask for a sense letter...")
        log.info(msg)
        # self.wait(msg=msg)
        senses=self.program.db.senses
        todo=len(senses)
        kcounts=collections.Counter([k.unformatted(self.analang,
                                                    self.glosslangs)[0]
                                    for k in senses
                                    if k.unformatted(self.analang,
                                                    self.glosslangs)
                                    ]
                                    ).most_common()
        if len(kcounts)<15: #When few choices, use first two letters
            kcounts=collections.Counter([k.unformatted(self.analang,
                                                    self.glosslangs)[:2]
                                        for k in senses
                                        if k.unformatted(self.analang,
                                                    self.glosslangs)
                                        ]
                                        ).most_common()
        letters=[{'code':k,'description':v} for k,v in kcounts]
        # log.info("Counts: {}".format(kcounts))
        # letters=list([(k,k,v) for k,v in kcounts])
        log.info("letters: {}".format(letters))
        if not letters:
            log.info(_("No senses; sort something?"))
            return
        letters=[{'code':None,'description':_("All words")}
        ]+letters
        w=_option_dialog(self,
                         title=_('Select Lexical Item'),
                         text=_('What letter does your sense start with?'),
                         optionlist=letters,
                         command=self.getsensetodobyletter)
        w.lift()
    def getcheck(self,guess=False,event=None,**kwargs):
        log.info(_("this sets the check"))
        log.info(_("Getting the check name..."))
        checks=self.program.status.checks(**kwargs)
        if self.program.params.cvt() == 'T' and not guess:
            # EVERY FRAME OF THE PS, whatever its form (Kent, 2026-10-12:
            # "offer all locations for a ps"). `status.checks()` holds only
            # the current form's frames — the engine's list — and choosing
            # one on another form switches the form (`setcheck`).
            try:
                checks=list(self.program.toneframes[
                                        self.program.slices.ps()])
            except (KeyError,TypeError):
                checks=[]
        self.withdraw()
        window=ui.Window(self,title=_('Select Check'))
        window.withdraw()
        if not checks:
            if self.program.params.cvt() == 'T':
                btext=_("Define a New Tone Frame")
                text=_("You don’t seem to have any tone frames set up.\n"
                "Click ‘{button}’ below to define a tone frame. \nPlease "
                "pay attention to the instructions, and if \nthere’s anything "
                "you don’t understand, or if you’re not \nsure what a tone "
                "frame is, please ask for help. \nWhen you are done making "
                "frames, click ‘Exit’ to continue.").format(button=btext)
                cmd=lambda w=window: self.addframe(window=w)
            else:
                btext=_("Return to {name}, to fix settings").format(name=self.program.name)
                text=_("I can’t find any checks for kwargs {kwargs}."
                        " Probably that means there is a problem with your "
                        " settings, or with your syllable profile analysis"
                        "").format(kwargs=kwargs)
                cmd=window.destroy
            ui.Label(window.frame, text=text, column=0, row=0, ipady=25)
            b=ui.Button(window.frame, text=btext,
                    cmd=cmd,
                    anchor='c',
                    column=0, row=1,sticky='')
            window.deiconify()
            b.wait_window(window)
            self.deiconify()
            log.info("Done getting checks without a check")
        elif guess is True:
            #kwargs with tosort,wsorted don't seem to ever be passed (yet)...
            self.program.status.makecheckok(**kwargs) #tosort=tosort,wsorted=wsorted)
            window.destroy() #never shown
            self.deiconify()
        else:
            log.info("Checks: {}".format(checks))
            if self.program.params.cvt() == 'T':
                checklist=checks
            else:
                checklist=[(c,self.program.params.cvcheckname(c)) for c in checks]
            text=_('What check do you want to do?')
            ui.Label(window.frame, text=text).grid(column=0, row=0)
            buttonFrame1=ui.ScrollingButtonFrame(window.frame,
                                    optionlist=checklist,
                                    command=self.program.settings.setcheck,
                                    window=window,
                                    column=0, row=4
                                    )
            count=len(buttonFrame1.bf.winfo_children())
            if self.program.params.cvt() == 'T':
                newb=ui.Button(buttonFrame1.bf,
                            text=_("New Frame"),
                            cmd=lambda w=window: self.addframe(window=w),
                            row=count+1)
            window.deiconify()
            buttonFrame1.wait_window(window)
            self.deiconify()
        """Make sure we got a value"""
        if self.program.params.check() not in checks:
            return 1
    def _getglyph(self,window,event=None, **kwargs):
        log.info(_("Asking for a group (_getglyph kwargs: {kwargs})").format(kwargs=kwargs))
        cvt=kwargs.get('cvt',self.program.params.cvt())
        if kwargs.get('toverify'):
            glyphs=self.program.alphabet.glyphdict()[cvt]
        else:
            glyphs=self.program.alphabet.glyphs()
        glyph=self.program.alphabet.glyph()
        # One whole question (see PICKER_QUESTIONS); it was assembled from
        # "What" + type + "do you want {purpose}?", with "other" spliced in.
        purpose=('compare' if kwargs.get('comparison')
                 else kwargs.get('purpose'))
        text=self.picker_question(purpose,
                                  self.program.params.cvtdict()[cvt]['sg'])
        if kwargs.get('comparison'):
            g2=list(glyphs)[:]
            g2.remove(self.program.alphabet.glyph())
            # log.info(f"_getglyph comparison options: {g2} ({type(g2)}))")
            if not g2:
                window.destroy()
                ErrorNotice(text=_("There don’t seem to be any glyphs "
                            "to compare with!"))
                return
            optionlist=g2
            command=self.program.settings.setgroup_comparison
        else:
            optionlist=glyphs
            command=self.program.alphabet.glyph
        ui.Label(window.frame,
                      text=text,
                      column=0, row=0)
        buttonFrame1=ui.ScrollingButtonFrame(window.frame,
                                 optionlist=optionlist,
                                 command=command,
                                 window=window,
                                 column=0, row=4
                                 )
        log.info("Done making _getglyph buttonframe")
    def _getgroup(self,window,event=None, **kwargs):
        """Window is called in getgroup"""
        log.info(_("Asking for a group (_getgroup kwargs: {kwargs})").format(kwargs=kwargs))
        purpose=kwargs.get('purpose') #see PICKER_QUESTIONS
        ps=kwargs.get('ps',self.program.slices.ps())
        cvt=kwargs.get('cvt',self.program.params.cvt())
        profile=kwargs.get('profile',self.program.slices.profile())
        check=kwargs.get('check',self.program.params.check())
        if (cvt == 'T' and None in [cvt, ps, profile, check]):
            ErrorNotice(parent=window.frame,
                          text=_("You need to set "
                          "\nCheck type (as Tone, currently {type}) "
                          "\nGrammatical category (currently {ps})"
                          "\nSyllable Profile (currently {profile}), and "
                          "\nTone Frame (currently {check})"
                          "\nBefore choosing a sort group!"
                          "").format(type=self.program.params.cvtdict()[cvt]['sg'], ps=ps,
                          profile=profile, check=check), column=0, row=0)
            return 1
        kwargs=grouptype(**kwargs) #this just fills in False
        # NA ("not applicable") is never a selectable group — don't offer it as a
        # button here (it is sorted/verified internally, but never presented).
        # groups_visible keeps whichever list kwargs asked for (wsorted/toverify/
        # torecord — this one chooser serves all three) and drops NA from it.
        #
        # EXCEPT the to-verify queue on an '=' check. Rule C ("NA is never
        # LISTED") governs lists you pick a TARGET from — sort buttons, the
        # reassignment buttons on the verify page. The to-verify queue is rule
        # B's: on an equality check the presort's not-equal remainder IS the
        # check's result set, and verifying NA is how the user pulls genuine
        # matches back out by hand. Applying rule C to this chooser's toverify
        # flavour meant that once the real group was done the list came back
        # EMPTY, so the branch below reported "you don't have lexemes grouped in
        # this check yet" and returned — verification died on every '=' check
        # (Kent 2026-07-31). status.groups(toverify=True) already applies rule
        # B's gate itself (_na_is_a_result), so asking it directly is safe.
        # REVERTED 1.13.10 (Kent 2026-07-31: "words are being presented to sort,
        # which had been sorted NA" → "i.e., major regression"). 1.13.7 put NA
        # back in this chooser's to-verify list for '=' checks, which made NA
        # verify pages reachable again — and an NA verify page's click action
        # REMOVES the word from NA, i.e. unsorts it. Losing sort work outranks
        # being able to verify, so NA is out of the list again until the verify
        # page's behaviour on NA is settled. This re-opens the 1.13.7 bug (an
        # '=' check whose only remaining group is NA reports "no lexemes
        # grouped in this check yet"); that is the lesser harm.
        groups=self.program.status.groups_visible(cvt=cvt,**kwargs)
        advance=self.program.status.nextgroup_visible
        if not groups:
            if cvt == 'σ': # no ps: syllable sorting carries none
                text=_("It looks like you don’t have {profile} lexemes "
                          "grouped in the ‘{check}’ check yet \n({kwargs})."
                          "").format(profile=profile,check=check,kwargs=kwargs)
            else:
                text=_("It looks like you don’t have {ps}-{profile} lexemes "
                          "grouped in the ‘{check}’ check yet \n({kwargs})."
                          "").format(ps=ps,profile=profile,check=check,kwargs=kwargs)
            ErrorNotice(parent=window.frame, text=text, column=0, row=0)
            return
        if kwargs.get('intfirst') and kwargs.get('guess'):
            l=[int(i) for i in self.program.status.groups(cvt=cvt,**kwargs)
                                    if str(i).isdecimal()]
            if l:
                self.program.settings.setgroup(str(min(l)),window)
            else:
                # `advance` auto-picks INSTEAD of showing the chooser, so it must
                # navigate the SAME list as `groups` above: _visible normally,
                # membership (NA included) on an '=' check's verify queue —
                # otherwise the auto-pick can never land on the one group left.
                advance(cvt=cvt,**kwargs)
                window.destroy()
            return
        elif kwargs.get('guess') or (len(groups) == 1
                                        and not kwargs.get('comparison')):
            advance(cvt=cvt,**kwargs)
            window.destroy()
            return
        cvt_name=self.program.params.cvtdict()[cvt]['sg']
        if kwargs.get('comparison'):
            #group() is not cvt aware, and may not be in the list: no .remove
            g2=[g for g in groups if g != self.program.status.group()]
            if not g2:
                window.destroy()
                ErrorNotice(text=_("There don’t seem to be any groups "
                            "to compare with!"))
                return
            if len(g2) == 1:
                self.program.settings.setgroup_comparison(g2[0],window)
                return
            ui.Label(window.frame,
                      text=self.picker_question('compare',cvt_name),
                      column=0, row=0)
            buttonFrame1=ui.ScrollingButtonFrame(window.frame,
                            optionlist=g2,
                            command=self.program.settings.setgroup_comparison,
                            window=window,
                            column=0, row=4
                            )
        else:
            ui.Label(window.frame,
                      text=self.picker_question(purpose,cvt_name),
                      column=0, row=0)
            # window.scroll=ui.ScrollingFrame(window.frame)
            # window.scroll.grid(column=0, row=1)
            # groups+=[(None,'All')] #put this first, some day (now confuses ui)
            # log.info("Groups: {}".format(groups))
            buttonFrame1=ui.ScrollingButtonFrame(window.frame,
                                     optionlist=[(None,_("All"))]+groups,
                                     command=self.program.settings.setgroup,
                                     window=window,
                                     column=0, row=4
                                     )
        log.info("Done making _getgroup buttonframe")
    # WHAT THE GROUP OR LETTER IS PICKED FOR, as whole sentences (Kent,
    # 2026-10-19). `purpose` used to be an English word dropped into "What
    # {type} do you want to {purpose}?" untranslated — 'join', or by default
    # 'to work with' ("…want to to work with?"). A group is never picked for
    # "work" in general: these are the reasons a page asks. No purpose is
    # the status line's chooser, which serves whatever the page does next.
    PICKER_QUESTIONS={
        None: N_("Which {type} do you want to work with?"),
        'verify': N_("Which {type} do you want to verify?"),
        'join': N_("Which {type} do you want to join?"),
        'name': N_("Which {type} do you want to name?"),
        'compare': N_("Which other {type} do you want to compare it with?"),
        }
    PICKER_TITLES={
        # Translators: {title} is a window title such as "Select Vowel".
        'verify': N_("{title} to Verify"),
        'join': N_("{title} to Join"),
        'name': N_("{title} to Name"),
        'compare': N_("{title} to Compare"),
        }
    def picker_question(self,purpose,type_name):
        t=self.PICKER_QUESTIONS.get(purpose)
        if t is None:
            log.warning("no picker question for purpose %r; using the "
                        "general one", purpose)
            t=self.PICKER_QUESTIONS[None]
        return _(t).format(type=type_name)
    def picker_title(self,purpose,title):
        t=self.PICKER_TITLES.get(purpose)
        return _(t).format(title=title) if t else title
    def getglyph(self,event=None,**kwargs): #guess=False,
        cvt=kwargs.get('cvt',self.program.params.cvt())
        if cvt in ['V','C']:
            purpose=('compare' if kwargs.get('comparison')
                     else kwargs.get('purpose'))
            cvt_name=self.program.params.cvtdict()[cvt]['sg']
            w=ui.Window(self, title=self.picker_title(purpose,
                        _('Select {type} Glyph').format(type=cvt_name)))
            self._getglyph(w,**kwargs)
            # w.wait_window(window=w)
            return w #so others can wait for this
    def getgroup(self,event=None,**kwargs): #guess=False,
        """I need to think though how to get this to wait appropriately
        both for single C/V selection, and for CxV selection"""
        # log.info("this sets the group")
        kwargs=grouptype(**kwargs) #if any should be True, set in wrappers above
        # log.info("getgroup kwargs: {}".format(kwargs))
        self.program.settings.refreshattributechanges()
        purpose=('compare' if kwargs.get('comparison')
                 else kwargs.get('purpose'))
        def title_mod(x):
            return self.picker_title(purpose,x)
        cvt=kwargs.get('cvt',self.program.params.cvt())
        if cvt == 'V':
            w=ui.Window(self,title=title_mod(_('Select Vowel')))
            self._getgroup(w,**kwargs)
            # w.wait_window(window=w)
        elif cvt == 'C':
            w=ui.Window(self,title=title_mod(_('Select Consonant')))
            self._getgroup(w,**kwargs)
            # self.frame.wait_window(window=w)
        elif cvt == 'CV':
            w=ui.Window(self,title=title_mod(_('Select Consonant/Vowel')))
            CV=''
            for kwargs['cvt'] in ['C','V']:
                self._getgroup(**kwargs)
                CV+=self.program.status.group()
            self.program.status.group(CV)
            # cvt = 'CV'
        elif cvt == 'T':
            w=ui.Window(self,title=title_mod(_('Select Framed Tone Group')))
            self._getgroup(window=w,**kwargs) #guess=guess,
            # windowT.wait_window(window=windowT) #?!?
        elif cvt == 'σ':
            # The syllable-prep primitives ('#_', '_#', 'syls') and the profile
            # checks. These fell through with `w` unbound, so "Sort Word profiles"
            # died on an UnboundLocalError at the return below (Kent 2026-08-21).
            # This is select-an-existing-group, so _getgroup is the right picker —
            # NOT sort_buttons.pick_syllable_profile, which generates NEW profiles
            # for one word and needs a profile class already set.
            params=self.program.params
            name=params.syllable_check_name(kwargs.get('check',params.check()))
            w=ui.Window(self,title=title_mod(
                        _('Which {type}?').format(type=name) if name
                        else _('Select Group')))
            self._getgroup(w,**kwargs)
        else:
            # Genuinely unknown cvt. Open something rather than crash, and say so
            # loudly — a caller landing here probably wants a different picker.
            log.warning("getgroup: no branch for cvt=%r; opening a generic "
                    "group picker. Check whether this caller wants another.",cvt)
            w=ui.Window(self,title=title_mod(_('Select Group')))
            self._getgroup(w,**kwargs)
        return w #so others can wait for this
    def getgroupwsorted(self,event=None,**kwargs):
        kwargs['wsorted']=True
        kwargs=grouptype(**kwargs)
        return self.getgroup(**kwargs)
    def getgrouptosort(self,event=None,**kwargs):
        kwargs['tosort']=True
        kwargs=grouptype(**kwargs)
        return self.getgroup(**kwargs)
    def getgrouptoverify(self,event=None,**kwargs):
        kwargs['toverify']=True
        kwargs=grouptype(**kwargs)
        return self.getgroup(**kwargs)
    def getgrouptorecord(self,event=None,**kwargs):
        kwargs['torecord']=True
        kwargs=grouptype(**kwargs)
        return self.getgroup(**kwargs)
    def runwindowcleanup(self):
        log.info(_("Shutting down runwindow"))
        if not self.exitFlag.istrue():
            self.deiconify()
        if self.program.towrite:
            log.info(_("Final write to lift"))
            self.maybewrite(definitely=True)
        else:
            log.info(_("No final write to lift"))
        ui.Window.cleanup(self) #Exitable; currently does nothing else
    def getrunwindow(self,msg=None,title=None):
        """Can't test for widget/window if the attribute hasn't been assigned,"
        but the attribute is still there after window has been killed, so we
        need to test for both."""
        if title is None:
            title=(_("Run Window"))
        if self.exitFlag.istrue():
            return
        # SAY WHO ASKED, AND WHAT IT COSTS. This is the app's most expensive
        # routine idiom — it DESTROYS any existing run window and builds a
        # new one, fullscreen, with a page to follow — and it logged nothing
        # at all. Kent's run (2026-09-16) created run windows 236 and 240
        # back to back: `Window.__init__` makes three children, so 236+3=239
        # and 240 is the very next widget, i.e. a whole window built,
        # fullscreened and thrown away with nothing built into it. The log
        # could not say which two callers those were, because the only line
        # naming a caller was inside `takekioskscreen` and named
        # `getrunwindow` itself.
        #   Two frames up, not one: one frame up is this method's caller and
        # that is the thing being identified; the frame above it says which
        # flow it belongs to, which is what distinguishes "two steps of one
        # page load" from "the same step twice".
        try:
            import traceback as _tb
            stack = _tb.extract_stack()[:-1][-2:]
            who = ' <- '.join('{}:{} in {}()'.format(
                                f.filename.rsplit('/', 1)[-1], f.lineno,
                                f.name) for f in reversed(stack))
        except Exception:
            who = 'caller unknown'
        # ANNOUNCED AFTER THE DECISION, not before it. This said
        # "DESTROYING the run window that already exists" whenever one
        # existed — which is now printed on the reuse path too, where
        # nothing is destroyed at all (Kent's log, 2026-09-16). A diagnostic
        # that reports an intention rather than an outcome is how the
        # `--window-size` run became unreadable earlier the same day.
        log.info("getrunwindow(title={!r}, msg={}) asked by {}"
                 "".format(title, 'yes' if msg else 'no', who))
        # REUSE THE WINDOW WE ALREADY HAVE. This destroyed it and built
        # another, every time, and the cost was a whole fullscreen window per
        # page load with nothing ever put in it: Kent's run, 2026-09-16,
        # created run window 233 for `_get_safe_window` (so `runcheck` had
        # somewhere to drive work), and then `sort()` asked again four widget
        # ids later, destroying 233 unused and building 237. Kent: "yeah,
        # let's not do that."
        #
        # THE RULE ALREADY EXISTED for the slice loop, one class up —
        # `sorting_engine.py:225`: "Reuse the SAME window for the next slice
        # (no on_quit/recreate churn)" — and :80 says never destroy and
        # recreate the kiosk window per slice. This is that rule applied
        # where the churn actually comes from, instead of at one call site.
        #
        # A REUSED WINDOW IS RE-EMPTIED AND RE-HIDDEN, so what this returns
        # is what it always returned: a hidden window with an empty frame,
        # whose title is the one asked for. Skipping that would show the
        # PREVIOUS page while the next one builds, or — after
        # `resetframe()` — an empty fullscreen page whose only control is
        # Exit, which is the fullscreen-with-only-quit (NBQ) item.
        #
        # NOT REUSED IF IT HAS QUIT. `exitFlag` is how every flow downstream
        # asks "did the user leave?", so handing back a window carrying a
        # true flag would read as the user quitting the new page before it
        # existed.
        existing = getattr(self, 'runwindow', None)
        reusable = False
        if existing is not None:
            try:
                reusable = (existing.winfo_exists()
                            and not existing.exitFlag.istrue())
            except Exception as e:
                log.info("run window reuse check failed ({!r}); "
                         "rebuilding".format(e))
                reusable = False
        if reusable:
            log.info("reusing run window {} (no destroy/recreate)"
                     "".format(getattr(existing, '_wid', '?')))
            try:
                existing.withdraw()
                existing.resetframe()
                existing.title(title)
                existing.cleanup = self.runwindowcleanup
                self._cover_run_window(existing, msg)
                self.withdraw()  # the task, as below
                self.guardvisible()
                return existing
            except Exception as e:
                # A reuse that half-worked is worse than a rebuild: fall
                # through and make a clean one rather than hand back a
                # window in an unknown state.
                log.info("run window reuse failed part-way ({!r}); "
                         "rebuilding".format(e))
        if existing is not None:
            log.info("run window {} DESTROYED and rebuilt (it could not be "
                     "reused)".format(getattr(existing, '_wid', '?')))
        self.clear_runwindow()
        # kiosk AT CREATION. Under webview this becomes
        # `create_window(fullscreen=True)`, so the window is never seen at
        # another size; the `takekioskscreen()` below then finds the state
        # already correct and sends nothing. Kent's 20fps filmstrip of one
        # page load (2026-09-16) is what this is for: the window appeared
        # decorated at 800x600, resized four times, and only then went
        # fullscreen — because the toggle is DEFERRED until the page loads
        # (his log: `replaying deferred [..., 'toggle_fullscreen']`).
        #   The call below STAYS: it is the fallback for a pywebview without
        # `fullscreen=`, it is what binds Escape as the way out, and under
        # tkinter it is a no-op repeat of an attribute already set.
        self.runwindow=ui.Window(self,title=title,withdrawn=True,kiosk=True)
        self.runwindow.title(title)
        # MODAL ON ITS TASK, which is the third link of the stack: the
        # chooser is behind the task, the task is behind its run window, and
        # closing each returns to the one below. Saying so is the only
        # placement statement a Wayland client may make, and it is what
        # `_reveal_parent_on_quit` reads to decide what comes back.
        # Best-effort by nature — see `declare_dialog_of`; a stack that
        # cannot be told is exactly as it was.
        try:
            self.runwindow.declare_dialog_of(self)
        except Exception as e:
            log.info("run window could not be declared modal on its task "
                     "({!r})".format(e))
        self.runwindow.takekioskscreen()
        self.runwindow.cleanup=self.runwindowcleanup
        self._give_runwindow_context(self.runwindow)
        self._cover_run_window(self.runwindow, msg)
        self.withdraw() #this is the parent of the runwindow, the task
        self.guardvisible()
        return self.runwindow

    def _give_runwindow_context(self, rw):
        """A RIGHT-CLICK MENU ON THE RUN WINDOW TOO. Only the task window had
        one, and the run window covers it, so the recording pages (Record
        Tone's among them) had no route to Sound Settings (Kent, 2026-10-22:
        "right click to get settings isn't working on the tone recording
        page"; "add that wherever we have a record button").
        THE SAME MENU AS THE TASK WINDOW'S: this window's setcontext (and the
        task mixins' it walks — Sound Settings, Record's transcription
        entries) writes to `self.context`, so point that at the run window's
        menu while it builds."""
        def setcontext():
            mine=self.__dict__.get('context')
            self.__dict__['context']=rw.context
            try:
                self.setcontext()
            finally:
                if mine is None:
                    self.__dict__.pop('context',None)
                else:
                    self.__dict__['context']=mine
        try:
            rw.setcontext=setcontext
            ui.ContextMenu(rw)
            setcontext()
        except Exception as e:
            log.info("run window gets no context menu ({!r})".format(e))

    def _runwindow_default_msg(self):
        """What a run window says while it builds, absent a caller's own.

        A METHOD, NOT A CLASS ATTRIBUTE. `_()` in a class body runs at
        IMPORT time, before `set_translator()` has installed the live
        translator (`utilities/i18n.py`), so the string would be frozen in
        English for the session no matter what interface language was
        chosen. Same trap as the f-string-before-translation finding in the
        recorder's 2026-05-04 audit, and easy to write by accident — I just
        did."""
        return _("Getting the next page ready…")

    def _cover_run_window(self, window, msg=None):
        """Put a wait on the run window BEFORE the task window is hidden.

        THE TWO BLANK INTERVALS WERE THIS. `getrunwindow` withdrew the task
        window while the run window was still hidden, so nothing was on
        screen until something later deiconified — and on Kent's 20fps
        contact sheet (2026-09-16) that is tiles 9-10 and 17-18, the second
        of them lasting 3.6 seconds. He counted six distinct states before
        the sort page appeared, two of them nothing at all: "much more than
        the presence of the bar, I'm concerned with the flashing of
        screens."
          The old code raised a wait here only when a `msg` was given AND
        the repo was mature, which is why the guard below exists at all —
        see `guardvisible`'s own docstring on the field bug where nothing
        revealed anything. Covering unconditionally makes that path
        impossible rather than guarded: there is always something on screen,
        and it always says what is happening.

        A MESSAGE EVEN WITHOUT ONE FROM THE CALLER. Most callers pass no
        `msg` because under tkinter a wait meant hiding the page, so asking
        for one was asking for a flicker. Here the wait IS the page until the
        content arrives, so silence is the worse default.

        Never raises: this is on the way to returning a window, and a failed
        cover must not cost the caller its window."""
        # `_runwindow_default_msg()`, the METHOD. This line still named the
        # class attribute it replaced, so the cover raised AttributeError on
        # every run window of every task, was caught below, and the run
        # window was never revealed by the cover's `thenshow` — the log said
        # "it will be blank until something reveals it" and, under webview,
        # nothing else does. When the caller then died as well (Kent's Sort
        # Tone NWAA, 2026-09-22, `soundsettings` not yet probed), the task
        # window had already been withdrawn at :3506 and there was no window
        # at all. Except-and-log hid a bug on every page for six days.
        try:
            window.wait(msg=msg or self._runwindow_default_msg(), thenshow=True)
        except Exception as e:
            log.error("could not cover the run window while it builds ({!r}); "
                      "it will be blank until something reveals it".format(e))

    RUNWINDOW_GUARD_MS=15000
    def guardvisible(self,delay=None):
        """Safety net: getrunwindow returns with BOTH windows hidden unless a
        wait was started, and that needs a msg AND a mature repo — so a caller
        that passes no msg, or any caller at all on a new repo, leaves nothing
        on screen and something later must deiconify. The 2026-07-29 field bug
        was exactly a path where nothing did: console only, and closing it lost
        the app. Rather than audit ~15 call sites and hope, make the mechanism
        incapable of it — if nothing is viewable when this fires, reveal the run
        window (empty is better than absent) and log it loudly, since a user with
        no window cannot file a useful report.

        This is the SCOPED guard, and it is now the junior partner: since 1.14.3
        `frontend.visibility.VisibilityWatchdog` polls for the same condition
        globally, for the life of the app, regardless of who withdrew what. Keep
        this one anyway — it knows WHICH run window belongs to the call in
        flight, so it can reveal the right page at 15s where the global one can
        only offer a generic target at 25s. Do not let the global poll drop below
        RUNWINDOW_GUARD_MS; a test guards that ordering."""
        if delay is None:
            delay=self.RUNWINDOW_GUARD_MS
        # The predicates live in frontend/visibility.py, shared with the GLOBAL
        # watchdog. One rule for "what counts as viewable", in one place: the
        # guard_ambient discovery (2026-08-27) had to be made once and must not
        # be re-derived differently by the two guards. This one passes its own
        # windows as extras, since it knows which call is in flight.
        anythingviewable=lambda: visibility.anything_viewable(
                                    self,getattr(self,'runwindow',None))
        haschildren=visibility.has_content
        def check():
            try:
                if self.exitFlag.istrue():
                    return
                if anythingviewable():
                    return
                # NEVER reveal an EMPTY window. Revealing the bare run window
                # showed a fullscreen block of theme colour whose only content was
                # its own exit button — which reads as "quit the app?" at exactly
                # the wrong moment (Kent 2026-08-24, on "Sort!"). A window with no
                # children isn't a window the user can do anything with, so a
                # build still in progress must not be interrupted by one.
                w=next((x for x in (getattr(self,'runwindow',None),self)
                            if haschildren(x)),None)
                if w is None:
                    log.warning("NO WINDOW: nothing viewable %sms after "
                            "getrunwindow, and nothing built to reveal. Some "
                            "caller left every window withdrawn.",delay)
                    return
                log.warning("NO WINDOW: nothing viewable %sms after getrunwindow; "
                        "revealing %s. Some caller left every window withdrawn.",
                        delay,w)
                w.deiconify()
            except Exception:
                log.exception("visibility guard failed")
        try:
            # Schedule on the ROOT, not on this window. 15s is a long time for a
            # task window to survive, and tkinter's after() wrapper deletes its
            # own command AFTER running the callback — on a widget destroyed
            # meanwhile that is an AttributeError it doesn't catch, surfacing as
            # a crash inside tkinter (Kent 2026-08-25). The root outlives every
            # page; `check` already tolerates its window being gone.
            host=None
            try:
                host=ui.default_root()
            except Exception:
                host=None
            (host or self).after(delay,check)
        except Exception:
            log.exception("could not schedule visibility guard")
    def isrunwindow(self):
        log.info(f"{hasattr(self,'runwindow')=}")
        widgets=[self]
        if hasattr(self,'runwindow'):
            widgets+=[self.runwindow]
        for w in widgets:
            # STOP AT A DEAD WIDGET. Every probe below raises TclError 'bad
            # window path name' on a destroyed window, so the old code turned a
            # diagnostic into an exception exactly when the thing it was called
            # to explain had happened (Kent 2026-08-27: the run window was gone,
            # and isrunwindow crashed instead of reporting the task window's
            # state). A diagnostic that dies on the interesting case is worse
            # than none.
            try:
                alive=w.winfo_exists()
                log.info(f"{w} {alive=}")
                if not alive:
                    continue
                log.info(f"{w} {w.winfo_ismapped()=}")
                log.info(f"{w} {w.winfo_viewable()=}")
                log.info(f"{w} {w.iswaiting()=}")
                log.info(f"{w} {w.state()=}")
                log.info(f"{w} {w.winfo_toplevel() == w=}")
            except Exception as e:
                log.info(f"{w} probe failed: {e}")
    def clear_runwindow(self):
        if hasattr(self,'runwindow'):
            self.runwindow.destroy()
            delattr(self,'runwindow')
    """Functions that everyone needs"""
    def show_report(self,event=None):
        counts,ps_profile_counts=self.program.db.report_counts()
        fields=['citation', 'lexical-unit', 'Plural', 'Imperative']
        l=[f"{field}:\t{counts[field]}" for field in fields 
                        if field in counts]
        ErrorNotice("\n".join(l))
        for ps in [i for i in ps_profile_counts if i in ['Noun','Verb']]:
            l=[f"{ps}:\n{'\n'.join([f'{profile}:\t{ps_profile_counts[ps][profile]}' 
                                for profile in ps_profile_counts[ps]])}" 
               ]
            ErrorNotice("\n".join(l))
    def updateazt(self,event=None):
        self.program.updateazt()
    def maybewrite(self,definitely=False):
        self.program.maybewrite(definitely=definitely)
    def killall(self):
        log.info(_("Shutting down Task"))
        #Don't confuse user; there's more input to come, maybe
        with self.waiting(msg=_("Closing down {name} and storing changes").format(
                                                                name=self.program.name
                                                                )):
            if self.program.towrite:
                log.info(_("Final write to lift"))
                self.maybewrite(definitely=True)
            else:
                log.info(_("No final write to lift"))
            self.program.settings.trackuntrackedfiles()
        collab=getattr(self.program,'collab',None)
        if collab:
            with self.waiting(msg=_("Synchronizing with your team")):
                collab.shutdown_sync()
            log.info(_("Done with collaboration shutdown sync"))
        for r in self.program.data_repo: #empty dict in collab mode
            self.program.data_repo[r].share()
            log.info(_("Done maybe committing/pushing to {repo}").format(repo=r))
        log.info(_("Saving settings for next time"))
        self.program.settings.storesettingsfile() #in case we added repos
        if getattr(self,'is_sound_task',False):
            self.program.settings.storesettingsfile(setting='soundsettings')
        log.info(_("Settings saved"))
        log.info(_("Killing window"))
        ui.Window.killall(self) #Exitable
        log.info(_("Window killed"))
    def track_thread(self,x):
        log.info(_("Thread for {thread} started").format(thread=x))
        self.thread_names.append(x)
    def untrack_thread(self,x):
        if x in self.thread_names:
            log.info(_("Finishing thread for {thread}").format(thread=x))
            self.thread_names.remove(x)
        else:
            log.info(_("Didn’t find thread for {thread}; can’t mark finished.").format(thread=x))
    def thread_update(self):
        if self.thread_names:
            log.info(_("{count} threads running: {threads}").format(count=len(self.thread_names), threads=self.thread_names))
            if not hasattr(self,'thread_update_thread') or not self.thread_update_thread:
                self.thread_update_thread=self.after(1000,self.thread_update)
            # log.info(f"Will update by {id=} in 1s {type(id)=}")
        else:
            log.info(_("Finished with all threads running"))
    def __init__(self, parent, **kwargs):
        log.info(_("Initializing TaskDressing for {task}").format(
                            task=self.task.__class__.__name__))
        self.parent=parent
        # self.program=parent.program should be set already
        self.menu=False #initialize once
        # if isinstance(self,TaskChooser):
        #     taskchooser=self
        # else:
        #     self.task=self
        #     taskchooser=self.parent
        #     self.program.status.task(self)
        # """Whenever this runs, it's the main window."""
        # taskchooser.mainwindowis=self
        """At some point, I need to think through which attributes are needed,
        and if I can get them all into objects, read/writeable with files."""
        """These are raw attributes from file"""
        """these are objects made by the task chooser"""
        # log.info(f"Ready to Inherit for {type(self)} ({program})")
        self.inherittaskattrs()
        # if hasattr(self,'task') and 
        if self.task.multicheck_scope:
            if hasattr(self.program.settings,'cvtstodo'):
                self.cvtstodo=self.program.settings.cvtstodo
            else:
                self.cvtstodo=['V']
        self.analang=self.program.params.analang() # Every task gets this here
        # super(TaskDressing, self).__init__(parent)
        for k in ['settings',
                    # 'menu',
                    'mainrelief','fontthemesmall',
                    'showdetails']:
            if not hasattr(self,k):
                    setattr(self,k,False)
        # Make the actual window
        ui.Window.__init__(self,parent,withdrawn=True) #always, until ready
        self.i_am_mainwindow()
        self.maketitle()
        ui.ContextMenu(self)
        self.tableiteration=0
        self.makestatusframe()
        # self.withdraw() #made visible by chooser when complete
        if not getattr(self,'is_chooser',False):
            self._taskchooserbutton()
        self._removemenus() #self.correlatemenus()
        # KIOSK IS FOR RUN WINDOWS, AND ONLY FOR RUN WINDOWS. This window is
        # the task's MAIN window — its title, its status lines, its start
        # button — and the work happens in the run window that
        # `getrunwindow()` creates, which kiosks itself (ui_shell.py:2773).
        # So nothing here takes the screen.
        #
        # THE DISTINCTION HAD BEEN LOST. This called `takekioskscreen()` for
        # every task window, with one exception carved out for the chooser on
        # 2026-09-10 — so "Add and Parse Words with Audio" came up owning a
        # 1920x1200 display to show a title, five status lines, one card and
        # two buttons, all in the top-left corner (Kent, 2026-09-15: "that
        # screen (the task mainwindow) should not be kiosk. did we loose the
        # distinction of runwindows (only) as kiosks?" — we had). Carving out
        # the chooser treated the symptom: the rule is about WHICH KIND OF
        # WINDOW, not about which task.
        #
        # Kiosk's reason is still good where it applies: a work page fills
        # the screen so nothing distracts from the work. A task's front page
        # is where you look around and decide, exactly like the chooser, and
        # a fullscreen page with no window dressing reads as the app having
        # taken over the machine.
        #
        # Nothing replaces it: both backends size a window to its content
        # (tkinter natively, webview via `fit_to_content`), which is what a
        # front page wants.
        log.info("task window: natural size, not kiosk (kiosk is for run "
                 "windows)")
        self.thread_names=list()
        #This withdrawn flag is only for the TaskChooser on startup
        if not self.exitFlag.istrue() and not kwargs.get('withdrawn'):
            self.deiconify()
from frontend.sort_buttons import (SortButtonFrame, _GroupButtonFrame,
    SortGroupButtonFrame, SortGlyphGroupButtonFrame)
class ImageFrame(ui.Frame):
    """I need to remove class references from here where possible,
    and sort out a program reference"""
    def getimage(self,reload=False):
        """this converts self.url (str) to self.image (ui.Image)"""
        """reload allows the frame to be built once and reused;
        this may be with the same url (if user selected a new image 
        for the same sense)"""
        if not self.url and not self.show_none:
            log.error("No url for ImageFrame")
            raise 
        if self.url in self.parent.theme.image_cache and not reload:
            self.image=self.parent.theme.image_cache[self.url]
        else:
            try:
                # log.info(_("trying to make image {image}").format(image=i))
                self.image=ui.Image(self.url)
                self.hasimage=True
                self.parent.theme.image_cache[self.url]=self.image
                # log.info(_("Image OK: {img}").format(img=img))
            except (AttributeError, Exception) as e:
                if e.args and ('value for "-file" missing' not in e.args[0] and
                        "couldn't recognize data in image file" not in e.args[0]):
                    log.info(_("ui.Image error: {error}").format(error=e))
                log.info(f"No image for {self.url}")
                self.image=self.theme.photo['NoImage'] #don't store!
                self.hasimage=False
        self.scale_image(pixels=self.pixels)
        # self.image=image.scaled #Imageframe.image = sense.image.scaled
    def scale_image(self,image=None,pixels=150,scaleto='height'):
        # This is here because ui.Image doens't have access to theme.scale
        if image is None:
            image=self.image
        image.scale(self.parent.theme.scale,pixels=pixels,scaleto=scaleto)
        # A 0-byte/corrupt image loads without raising but yields no scaled
        # bitmap, so every later `.scaled` access (reloadimage, citationframe…)
        # would crash. Fall back to NoImage so navigation survives a bad file.
        if getattr(image,'scaled',None) is None:
            log.info("Image '{}' has no scaled bitmap (corrupt/0-byte?); "
                     "using NoImage.".format(getattr(self,'url','?')))
            no=self.parent.theme.photo['NoImage']
            no.scale(self.parent.theme.scale,pixels=pixels,scaleto=scaleto)
            if image is self.image:
                self.image=no
    def pluralframe(self):
        ui.Label(self,text='',image=self.image.scaled,
                compound='bottom',
                sticky='e',
                ipadx=10,
                row=0,column=0)
        ui.Label(self,text='',image=self.image.scaled,
                compound='bottom',
                sticky='w',
                ipadx=10,
                row=0,column=1)
    def imperativeframe(self):
        try:
            image1=self.program.theme.photo['Order!']
            self.scale_image(image=image1,pixels=300) #300 wide
            image2=self.image.scaled
            # log.info("image1.scaled: {} ({})".format(image1.scaled,type(image1.scaled)))
            # log.info("image2: {} ({})".format(image2,type(image2)))
            image1.scaled.paste(image2)
            bgl=ui.Label(self,text='',image=image1.scaled,
                compound='center',
                sticky='ew',
                row=0,column=0)
        except Exception:
            ui.Label(self,text='!',image=self.image.scaled,
                compound='left',sticky='ew',font='title',
                row=0,column=0)
    def citationframe(self):
        l=ui.Label(self,text='',image=self.image.scaled,
            compound='center',sticky='ew',
            anchor='center',
            row=0,column=0)
        # log.info(l.grid_info())
    def changeurl(self,url):
        if self.url != url:
            self.url=url
            self.reloadimage()
    def reloadimage(self):
        self.getimage(reload=True)
        for child in self.winfo_children():
            if isinstance(child,ui.Label):
                child['image']=self.image.scaled
    def __init__(self, parent, url, *args, **kwargs):
        """Parent: where it goes; url: what it shows"""
        """This is now called with url, not sense."""
        #These shouldn't go to frame:
        self.url=url #kwargs.pop('url',None)
        self.ftype=kwargs.pop('ftype',None)
        self.pixels=kwargs.pop('pixels',150)
        self.show_none=kwargs.pop('show_none',False)
        super(ImageFrame, self).__init__(parent, *args, **kwargs)
        self.getimage()
        if self.ftype == 'pl':
            self.pluralframe()
        elif self.ftype == 'imp':
            self.imperativeframe()
        else:
            self.citationframe()
class Splash(ui.Window):
    # BOOT ONLY: visible, but not a surface the user can work in. It still
    # counts for the visibility guards — a splash on screen means "something is
    # happening", which is exactly the evidence they should accept — but it must
    # NOT count as "the app came up", because the whole of _run_setup
    # (FileParser, repocheck, Settings, the analyzers) runs after it, and that
    # is the failure window the restart marker exists to describe. So the
    # marker's clear waits for the chooser or a task window. Kent, 2026-09-01:
    # "So it should clear as soon as we see the 'loading' splash screen?" No.
    # Any other window that is visible during boot but not yet usable should
    # carry this flag too. Distinct from guard_ambient, which means "viewable
    # but never a work surface, at any point in the session".
    boot_only = True
    def maketexts(self):
        if self.exitFlag.istrue():
            return
        self.labels['v']['text']=_("Version: {version}").format(version=self.program.version)
        self.labels['v2']['text']=_("updated to {date} ({date_rel})").format(date=self.program.source_repo.lastcommitdate(), date_rel=self.program.source_repo.lastcommitdaterelative())
        self.labels['textl']['text']=_("Your dictionary database is loading...")
        self.labels['text']['text']=_("{azt} is a computer "
                "program that accelerates community-based language development "
                "by facilitating the sorting of a beginning dictionary "
                "by vowels, consonants and tone. (more in help:about)").format(azt=self.program.name)
        self.labels['titletext']['text']=(_("{azt} Dictionary and Orthography "
                                        "Checker").format(azt=self.program.name))
        self.update_idletasks()
    def draw(self):
        # self.update()
        self.deiconify() #show after placement
        self.update_idletasks()
    def progress(self,value):
        if self.exitFlag.istrue():
            return
        self.progressbar.current(value)
    def __init__(self, program):
        self.program=program
        # try:
        #     parent.withdraw()
        #     noparent=False
        # except AttributeError:
        #     parent=self.program.tk_root
        super(Splash, self).__init__(self.program.tk_root,exit=0)
        self.withdraw() #don't show until placed
        self.labels={'titletext':ui.Label(self.frame, text='', pady=10,
                        font='title',anchor='c',padx=25,
                        row=0,column=0,sticky='we'
                        ),
                        'v':ui.Label(self.frame, text='', anchor='c',padx=25,
                        row=1,column=0,sticky='we'
                        ),
                        'v2':ui.Label(self.frame, text='', anchor='c',padx=25,
                        row=2,column=0,sticky='we'
                        ),
                        'photo':ui.Label(self.frame, image='transparent',text='',
                        row=3,column=0,sticky='we'
                        ),
                        'textl':ui.Label(self.frame, text='', padx=50,
                                    wraplength=int(self.winfo_screenwidth()/2),
                                    row=4,column=0,sticky='we'
                                    ),
                        'text':ui.Label(self.frame, text='', padx=50,
                                    wraplength=int(self.winfo_screenwidth()/2),
                                    font='italic',
                                    row=6,column=0,sticky='we'
                                    )
                    }
        self.maketexts()
        self.title(self.labels['titletext']['text'])
        self.progressbar=ui.Progressbar(self.frame,
                                orient='horizontal',
                                mode='determinate', #or 'indeterminate'
                                row=5,column=0)
        self.w = self.winfo_reqwidth()
        x=int(self.parent.winfo_screenwidth()/2-(self.w/2))
        self.h = self.winfo_reqheight()
        y=int(self.parent.winfo_screenheight()/2 -(self.h/2))
        # self.geometry('+%d+%d' % (x, y))
        self.labels['v'].bind('<Button-1>',
                        lambda e,x=self:x.program.updateazt(parent=x))
class ResultWindow(ui.Window):
    def __init__(self, parent, msg=None, title=None):
        """Can't test for widget/window if the attribute hasn't been assigned,
        but the attribute is still there after window has been killed, so we
        need to test for both."""
        if title is None:
            title=(_("Result Window"))
        super().__init__(parent,title=title)
        self.lift()
        if msg:
            self.wait(msg=msg)
class LiftChooser(ui.Window,HasMenus):
    """this class allows the user to select a LIFT file, including options
    to start a new one (live or demo), or copy from USB."""
    def newfile_page(self):
        self._new_w=ui.Window(self.program.tk_root,title=_("Start New LIFT Database"))
        defaults={'pady':20,'padx':20,'column':0,'sticky':'w','gridwait':True}
        # THE FRAMES ARE PLACED HERE OR BY NAME BELOW, never by accident.
        # `gridwait=True` in `defaults` is for the children that appear later
        # (the code label, the "Use this code" button, the dialect button),
        # and the frames inherited it through `**defaults` — so `title_frame`
        # and `code_frame` were created removed and NOTHING ever gridded them.
        # Under tkinter the page opened with no title, no instructions, no
        # code and no button (Kent's screenshot, 2026-09-22); the webview page
        # happened to show them, which is the two backends disagreeing, not
        # either being right. The title is placed now; the code frame is
        # placed by `update_code` when there is a code to show.
        self.title_frame=ui.Frame(self._new_w.frame, row=0,
                                  **{**defaults,'gridwait':False})
        self.code_frame=ui.Frame(self._new_w.frame, row=1, **defaults)
        # HIDDEN UNTIL THERE IS A CODE TO SHOW — A CHANGE, NOT A FIX (Kent,
        # 2026-09-28). The code line was
        # visible from the moment the page opened, and that was INTENTIONAL;
        # nothing was broken about it. Kent: *"this is a change, not a fix. it
        # was there intentionally, but I find it distracting"* — *"the
        # 'code:...' line should show up after the user has typed something in
        # the box."* So this is a preference about when to reveal it, and if
        # the old behaviour is ever wanted back, deleting this one line is the
        # whole revert.
        #   `gridwait=True` in `defaults` did not achieve this on its own: the
        # webview backend placed the frame regardless. Saying it explicitly
        # makes both backends agree, and matches subtags_frame three lines
        # below, which has always been explicit for the same reason.
        self.code_frame.grid_remove()
        self.entryframe=ui.Frame(self._new_w.frame, row=2, **defaults)
        self.subtags_frame=ui.Frame(self._new_w.frame, row=3, **defaults)
        self.subtags_frame.grid_remove()
        # title children
        title=_("What is your language code?")
        text=_("Type the name of your language in the field, then find and select the full name below.")
        t=ui.Label(self.title_frame, text=title, font='title', column=0, row=0)
        l=ui.Label(self.title_frame, text=text, column=0, row=1)
        # code children
        self.code_label=ui.Label(self.code_frame, text=_('code: '),
                                font='readbig', row=0, **defaults)
        self.use_code_button=ui.Button(self.code_frame,
                                        text='<= '+_("Use this code"),
                                        command=self._new_w.destroy,
                                        font='readbig',
                                        state='disabled',
                                        **{**defaults,'column':1,'padx':20}
                                    )
        self.entry_field=ui.EntryField(self.entryframe,
                                        text=self.analang_entry,
                                        font='normal',
                                        width=10,
                                        row=1,
                                        # column=0,
                                        # sticky='w',
                                        **defaults)
        self.list_of_possibles=ui.ListBox(self.entryframe,
                                        command=self.lang_name_selected,
                                        font='default',
                                        height=1,
                                        width=10,
                                        row=2,
                                        # column=0,
                                        # gridwait=True,
                                        # sticky='w',
                                        **defaults)
        #Above this is shown on open, below after a language has been selected:
        self.private_use_frame=ui.Frame(self.subtags_frame, **defaults)
        # this
        self.show_private_w=ui.Button(self.private_use_frame,
                            text=_("I’m working on a dialect of this language"),
                            command=self.show_private_use,
                            r=0, **defaults
                        )
        # alternates with this
        self.private_use_fields=ui.Frame(self.private_use_frame, **defaults)
        instructions=ui.Label(self.private_use_fields, r=0, c=0, colspan=2,
                                text=_("give two to eight (2-8) characters "
                                        "to identify your dialect"))
        prefix=ui.Label(self.private_use_fields, text='x-',
                                                r=1, c=0, sticky='e')
        self.entry_field_2=ui.EntryField(self.private_use_fields,
                                        textvariable=self.variant_entry,
                                        font='normal', width=10, r=1,
                                        **{**defaults,'column':1})
        # and this frame:
        self.territory_frame=ui.Frame(self.subtags_frame, **{**defaults,'column':1})
        instructions=_("This language is spoken in multiple territories; "
                        "where are you working?")
        self.no_country_text=_("Multiple/all territories") #used on each rebuild
        ui.Label(self.territory_frame,
                text=instructions,
                row=0, **defaults,
                # column=0,
                # gridwait=True,
                # sticky='w'
                )
        options=[self.no_country_text]# initial default. later: +list(lang_obj.regions)
        max_len=max(len(i) for i in options)
        self.list_of_territories=ui.ListBox(self.territory_frame,
                                        command=self.territory_selected,
                                        optionlist=options,
                                        font='default',
                                        height=min(5,len(options)),
                                        width=max_len,
                                        row=1, **defaults,
                                        # column=0,
                                        # gridwait=True,
                                        # sticky='w'
                                        )
        log.info("newfile_page done")
    def set_up_variables(self):
        self.analang_entry=ui.StringVar()
        self.variant_entry=ui.StringVar()
        self.territory_entry=ui.StringVar()
    def startnewfile(self):
        self.program.tk_root.unbind_all('<Button-1>')
        self.program.tk_root.unbind_all('<Return>')
        self.set_up_variables()
        self.newfile_page()
        self.make_lang_entry()
        self._new_w.mainwindow=False
        self.wait_window(self._new_w)
        log.info(f"Done waiting; {self._new_w.exitFlag.istrue()=}")
        if not self._new_w.exitFlag.istrue(): #true w/ X or Exit, not "Use..."
            return self.analang_code_complete()
    def make_lang_entry(self):
        """This should be pulled into it's own class, so we can source it here and in sound_ui the same way."""
        self.entryframe.grid()
        self.entry_field.grid()
        self.trace_analang_entry()
        self.entry_field.focus_set()
    def trace_analang_entry(self):
        def focus_list(event):
            self.list_of_possibles.focus_set()
            return("break")
        # log.info("trace_analang_entry")
        self.analang_entry.trace=self.analang_entry.trace_add('write',
                                                            self.show_possibles)
        self.entry_field.bind('<Down>',focus_list)
        # log.info("trace_analang_entry OK")
    def untrace_analang_entry(self):
        # log.info("untrace_analang_entry")
        try:
            self.analang_entry.trace_remove('write',self.analang_entry.trace)
            # log.info("untrace_analang_entry OK")
        except Exception:
            pass
    def show_possibles(self,*args):
        try:
            self._show_possibles()
        except Exception as e:
            log.error(f"show_possibles failed: {e}", exc_info=True)
    def _show_possibles(self):
        value=self.analang_entry.get()
        log.info(f"Updating Possibles for '{value}'")
        self.hide_subtag_frames()
        self.entry_field.configure(width=max(10,len(value)))
        if not value:
            self.list_of_possibles.grid_remove()
            self.iso=''
            self.update_code() #remove code and button
            return
        self.list_of_possibles.delete(0, "end")
        self.list_of_possibles.grid()
        self.l_codes=self.program.languages.get_codes(value)
        log.info(f"found these codes for {value}: {self.l_codes}")
        self.l_codes=list(self.l_codes)[:20] #preserve order from here on out
        if not self.list_of_possibles.winfo_viewable():
            self.list_of_possibles.dogrid()
        if not self.l_codes:
            # log.info("no l_codes")
            self.options=[f"Error: '{value}' not found"]
            # log.info("get OK")
            self.list_of_possibles.config(state='disabled')
        else:
            # log.info("yes l_codes")
            objs=[self.program.languages.get_obj(i) for i in self.l_codes]
            # log.info("get_obj OK")
            self.options=[i.full_display() for i in objs]
            # log.info("options OK")
            self.list_of_possibles.config(state='normal')
        # log.info(f"self.options: {self.options}")
        for i in self.options:
            self.list_of_possibles.insert("end", i)
        max_value_len=max([0]+[len(self.list_of_possibles.get(i))
                    for i in range(len(self.list_of_possibles.get(0,'end')))])
        # FIVE, not four (Kent, 2026-09-28: "let's make the initial size on the
        # language scrollbox max at 5 languages, not three"). The cap is what
        # decides how many matches you can see without scrolling, and this list
        # is the one you actually pick from. The TERRITORY list below still
        # caps at four; it was not asked about, and it is chosen from far less
        # often. If the two should agree, the other number is at the
        # `list_of_territories.configure` call.
        self.list_of_possibles.configure(width=max(10,max_value_len),
                                        height=min(5,len(self.options)))
        log.info(f"Done updating possibles for '{value}'")
    def lang_name_selected(self,*args):
        log.info("lang_name_selected")
        if not self.list_of_possibles.curselection():
            return
        this_index=self.list_of_possibles.curselection()[0]
        self.iso=self.l_codes[this_index]
        self.update_code()
        log.info(f"iso: {self.iso}")
        value=self.list_of_possibles.get(this_index)
        self.untrace_analang_entry() #don't redo possibles here
        self.analang_entry.set(value)
        self.trace_analang_entry()
        self.entry_field.configure(width=max(10,len(value)))
        self.show_subtag_frames()
    def update_code(self,*args):
        self.code=self.iso
        if not self.iso:
            self.check_tag_validity()
            self._new_w.update_idletasks()
            self.code_label['text']=f"code: {self.code}"
            # AND HIDE IT AGAIN. `_show_possibles` calls this when the entry
            # box has been emptied, with the comment "remove code and button"
            # — which nothing here did, so the line stayed on screen reading
            # "code: " with nothing after it. That is the same distraction
            # Kent asked to defer at page open (2026-09-28), arrived at from
            # the other direction, so it follows the same rule: no text in the
            # box, no code line.
            self.code_frame.grid_remove()
            return
        if self.territory_entry.get():
            self.code+='-'+self.territory_entry.get()
        if self.variant_entry.get():
            self.code+='-x-'+self.variant_entry.get().lower() #in case caps
        self.code_label['text']=f"code: {self.code}"
        self.code_frame.grid()      # the frame too, or its children are placed in nothing
        self.code_label.grid()
        self.use_code_button.grid()
        self.check_tag_validity()
        log.info(f"Code now {self.code=}")
    def hide_private_use(self):
        try:
            self.private_use_fields.grid_remove()
            self.show_private_w.grid()
        except Exception:
            pass
    def show_private_use(self,event=None):
        """The user needs to ask to see this field"""
        self.show_private_w.grid_remove()
        self.private_use_fields.grid()
        self.variant_entry.trace_add('write', self.update_code)
        self.entry_field_2.focus_set()
    def territory_selected(self,*args):
        this_index=self.list_of_territories.curselection()[0]
        if this_index:
            name=self.list_of_territories.get(this_index)
            code=[k for k,v in self.program.languages.region_codes_names.items()
                        if name == v].pop()
            self.territory_entry.set(code)
        else:
            self.territory_entry.set('')
        self.update_code()
    def hide_subtag_frames(self):
        try:
            self.subtags_frame.grid_remove()
            self.hide_private_use()
        except Exception:
            pass
    def show_subtag_frames(self):
        # log.info("show_subtag_frames")
        self.subtags_frame.grid()
        self.private_use_frame.grid()
        lang_obj=self.program.languages.get_obj(self.iso)
        if len(lang_obj.regions) > 1:
            self.list_of_territories.delete(0, "end") #delete
            for i in [self.no_country_text]+list(lang_obj.regions):
                self.list_of_territories.insert("end", i)
            max_value_len=max([0]+[len(self.list_of_territories.get(i))
                    for i in range(len(self.list_of_territories.get(0,'end')))])
            self.list_of_territories.configure(width=max(10,max_value_len),
                                        height=min(4,len(lang_obj.regions)))
            self.territory_frame.grid()
        else: #if len(lang_obj.regions):
            self.territory_frame.grid_remove()
        self.use_code_button.grid()
    def check_tag_validity(self):
        def no_good():
            self.use_code_button.configure(state='disabled')
        def code_ok():
            self.use_code_button.configure(state='normal')
        if self.code:
            for code in [langtags.tone_code,
                        langtags.phonetic_code,
                        langtags.audio_code]:
                if code in self.code:
                    no_good()
                    self.use_code_button['text']=f"'{code}' invalid"
                    return
            if langtags.tag_is_valid(self.code):
                # log.info("tag valid")
                code_ok()
                return
        # log.info(f"tag not valid {self.code=}")
        no_good()
    def analang_code_complete(self):
        try:
            return self._analang_code_complete()
        except Exception as e:
            self.waitdone()
            log.error(f"analang_code_complete failed: {e}", exc_info=True)
    def _analang_code_complete(self):
        log.info("analang_code_complete: self.code={}".format(self.code))
        if not self.code:
            ErrorNotice(_("There doesn’t seem to be an ethnologue code ({code})")
                        .format(code=self.code),wait=True)
            return
        # waiting() guarantees the progress dialog closes even if the work
        # below raises or returns early. Capture the outcome inside the block
        # and show any modal error after it, so the spinner is gone first.
        error_text=None
        filename=None
        with self.waiting(msg=_("Setting up new LIFT file now."), thenshow=True):
            log.info("Beginning Copy of stock to new LIFT file.")
            t=templates.CAWL(self.program,analang=self.code)
            if t.error_text:
                error_text=t.error_text
            else:
                self.template_obj=t
                for p in self.template_obj.fill_db_images():
                    self.waitprogress(p)
                self.template_obj.db.write()
                self.store_analang()
                self.program.db=self.template_obj.db
                # self.notify_newfilelocation(self.template_obj.db.filename)
                log.info("analang_code_complete complete")
                filename=str(self.template_obj.db.filename)
        if error_text:
            ErrorNotice(error_text,wait=True)
            return
        return filename
    def clonefromUSB(self):
        def makenewrepo(repoclass,mediadir):
            repo=repoclass(mediadir)
            if (hasattr(repo,'files') #fails if no exe
                and repo.exists()): #tests for .code dir
                    log.info(_("Found {code} Repository! ({mediadir})").format(code=repo.code, mediadir=mediadir))
                    dirname=repo.dirname
                    # log.info("repo in {} directory".format(dirname))
                    newdirname=file.getfile(homedir).joinpath(dirname)
                    if newdirname.suffix == '.'+repo.code: #strip this on clone
                        newdirname=newdirname.with_suffix('')
                    if file.exists(newdirname):
                        # log.info("Exists!")
                        msg=_("The directory {newdirname} already exists, so I’m "
                                "not going to copy your data there."
                                "\nDo you already have your data on your "
                                "computer? \nIf so, click ‘{other}’ on the next "
                                "screen.").format(newdirname=newdirname,other=self.other)
                        log.info(msg)
                        ErrorNotice(msg,wait=True)
                        return
                    log.info("cloning repo to {} directory".format(newdirname))
                    repo.clonefromUSB(newdirname)
                    newrepo=repoclass(newdirname)
                    if newrepo.exists():
                        return newrepo
            else:
                log.info("No {} repo at {}".format(repoclass,mediadir))
        log.info("starting clone from USB")
        mediadir=file.getmediadirectory() #ask where it is
        log.info(f"{mediadir=}")
        homedir=file.gethome() #don't ask where to put it
        # log.info("Media dir: {}; home: {}".format(mediadir,homedir))
        if not mediadir:
            log.info(f"No media directory {mediadir=} {homedir=}")
            return
        log.info(f"Media directory {mediadir=} {homedir=}")
        if not file.exists(homedir): #this should never happen
            ErrorNotice(_("I can’t find your home directory ({homedir}); please "
                        "submit a bug report!").format(homedir=homedir))
        newrepo=None
        from backend.core.vcs import Git, Mercurial
        newrepo=makenewrepo(Git,mediadir)
        if not newrepo:
            log.info("trying with Mercurial")
            newrepo=makenewrepo(Mercurial,mediadir)
        if not newrepo: # if there, already exists
            log.error(_("Couldn’t find a repository at {mediadir}").format(mediadir=mediadir))
        filename=self.findrepolift(newrepo) #find the lift file
        # log.info("found filename {}".format(filename))
        if filename: #this will be None, if no or multiple *.lift files
            # log.info("using filename {}".format(filename))
            newfile=newrepo.url.joinpath(filename) #make file a url
            # log.info("using newfile {}".format(newfile))
            if file.exists(newfile): #should always be there
                # log.info("notifying newfile {}".format(newfile))
                # self.notify_newfilelocation(newfile) #tell user where to find it
                # log.info("returning newfile {}".format(newfile))
                return newfile
            else:
                log.error(_("looks like there was a problem finding "
                            "your new file. ({newfile})").format(newfile=newfile))
        else:
            msg=_("It looks like the repository was cloned, but "
                        "I can’t find just one lift file."
                        "\nTell {azt} which file you want to "
                        "Analyze on the next page.").format(azt=self.program.name)
            # log.info(msg)
            ErrorNotice(msg,wait=True)
    def findrepolift(self,repo):
        # log.info("Looking for just one LIFT file ({}).".format(repo.files))
        l=[i for i in repo.files if str(i).endswith('.lift')]
        if len(l) == 1:
            log.info("Found just one LIFT file: {}".format(l))
            return l[0]
        else:
            # I could, if this becomes a problem, return the shortest filename,
            # or on that contains the ISO code, but I think this is sane enough
            # for now —anyone with more than one *.lift file should know what
            # they're doing
            log.info(_("returned more or less than one lift file! ({list})")
                    .format(list=l))
    def store_analang(self): #basename
        mgr=settings.SettingsManager(self.template_obj.db.filename)
        # mgr.project.set('glosslangs',['fr'])
        mgr.project.set('analang',self.template_obj.db.analang)
        # mgr.ui.set('buttoncolumns',2)
        mgr.save_all()
        log.info(f"Stored default settings for next run.")
    def makeCAWLdemo(self):
        title=_("Make a Demo LIFT Database")
        w=ui.Window(self.program.tk_root,title=title)
        w.withdraw()
        w.mainwindow=False
        t=ui.Label(w.frame, text=title, font='title', row=0, column=0)
        inst=_("Which language would you like to study, in this demonstration "
                "of what {azt} can do?").format(azt=self.program.name)
        t=ui.Label(w.frame, text=inst, row=1, column=0, columnspan=2)
        demo=templates.CAWL(self.program,demo=True) #code doesn't exist yet
        # log.info(f"{demo=} {type(demo)=}")
        # log.info(f"{demo.error_text=} {demo.db.glosslangs=}")
        if demo.error_text:
            ErrorNotice(demo.error_text,wait=True)
            return
        # self.program.settings doesn't exist yet!
        settings.Settings.langnames(self,demo.db.glosslangs) #sets self.languagenames
        opts=[(i,self.languagenames[i]) for i in demo.db.glosslangs] #use codes; show names
        # log.info(f"{opts=}")
        s=ui.ScrollingButtonFrame(w.frame,
                                    optionlist=opts,
                                    command=self.submitdemolang,
                                    window=w, sticky='',
                                    column=0, row=2)
        w.deiconify()
        w.wait_window(w)
        if not hasattr(self,'demolang') or not self.demolang:
            log.info("User exited without selecting a language.")
            return
        else:
            log.info("User selected a language: {}.".format(self.demolang))
        # waiting() guarantees the progress dialog closes even on early
        # return / exception; capture outcome and show modal errors after.
        already_exists=False
        error_text=None
        filename=None
        with self.waiting(msg=_("Setting up {lang} for use...").format(lang=self.demolang)):
            demo.init_w_code_and_filename(self.demolang,demo=True)
            if demo.error_text:
                log.info(demo.error_text)
            #if the above error_text shows a file/directory already there, the user may want to use it.
            log.info(f"{demo.filename=}")
            if file.exists(demo.filename): #in this case, init_w_code_and_filename will not have finished.
                already_exists=True
            elif not demo.filename:
                error_text=demo.error_text
            else:
                demo.convertglosstocitation(self.demolang)
                for p in demo.fill_db_images():
                    self.waitprogress(p)
                demo.db.write()
                self.program.db=demo.db
                filename=str(demo.filename)
        if already_exists:
            ErrorNotice(_("File {newfile} already exists! \nUse it?").format(newfile=demo.filename),
                        wait=True,
                        button=(_("Yes!"),lambda event,x=str(demo.filename):
                                self.setfilenameandcontinue(x,restart=True))
                        )
            return
        if error_text is not None:
            ErrorNotice(error_text,wait=True)
            return
        return filename
    def submitdemolang(self,choice,window): #event=None):
        # log.info(_("picked {choice}, from {glosslangs}").format(choice=choice, glosslangs=self.cawldb.glosslangs))
        self.demolang=choice
        window.destroy()
    def notify_newfilelocation(self,newfile):
        #Do users care about this? it may be useful for USB cloning?
        return #not for now
        msg=_("Your new LIFT file is at {newfile}."
                "\nIf you don’t want it there, close {azt} and move the whole "
                "{folder} folder wherever you like."
                "\nThen open {azt} and tell it where you put the LIFT file."
                ).format(newfile=newfile,
                        folder=file.getfilenamedir(newfile),
                        azt=self.program.name)
        # log.info(msg)
        ErrorNotice(msg,title=_("New LIFT file location"),wait=True)
    def setfilename(self, choice, window, event=None):
        log.info(f"Calling setfilename with {choice=} {window=} {event=}")
        self.withdraw()
        restart=False
        if choice == 'New':
            name=self.startnewfile()
        elif choice == 'Team':
            name=self.pickteamproject()
        elif choice == 'Other':
            name=file.lift()
        elif choice == 'Clone':
            log.info("trying clone from USB")
            name=self.clonefromUSB()
            # restart=True #Why would this be necessary?
        elif choice == 'Demo':
            log.info("Making a CAWL demo database")
            name=self.makeCAWLdemo()
            # restart=True
        else:
            name=choice
        # log.info(f"{self.name if hasattr(self,'name') else "no self.name!"}")
        log.info(f"selected result {name=}")
        if name:
            self.setfilenameandcontinue(name,restart)
        elif not hasattr(self,'name') or not self.name: #If not either, trust that Demo is working
            self.deiconify() #let user pick again
    def pickteamproject(self):
        """Open the collab daemon's project picker (GitHub sign-in /
        list / clone / create) and return the chosen .lift path, or
        None on cancel/failure. Blocks while the picker is open."""
        log.info("Opening the team project picker")
        from backend.core import collab
        name,err=collab.pick_team_project()
        if err:
            notify_error(err,title=_("Collaboration"))
        return name
    def setfilenameandcontinue(self,name,restart=False,event=None):
        log.info(_("Running setfilenameandcontinue with "
                    "name={name} and restart={restart}").format(name=name, restart=restart))
        self.program.filename=name
        self.program.lexicon_filename=None #a new project opens its own lexicon
        file.writefilename(name)
        self.destroy()
        if (hasattr(self.program,'taskchooser') and 
                    hasattr(self.program.taskchooser,'splash') and
                    self.program.taskchooser.splash.winfo_exists()):
            self.program.taskchooser.splash.deiconify()
        if restart:
            sysrestart()
    def displayname(self,filename):
        """Ultimately, it would be nice to return some lift-internal name here"""
        log.info(f"working on {filename}")
        name=file.getfilenamefrompath(filename)
        if file.parentfrompath(filename)+'.lift' == name:
            return name
        else:
            return file.fileandparentfrompath(filename)
    def __init__(self,program):
        # self.filechooser=chooser #main.FileChooser
        self.program=program
        # self.parent=self.program.tk_root
        super(LiftChooser, self).__init__(self.program.tk_root)
        self.title(_("Select LIFT Database"))
        ui.ContextMenu(self)
        text=_('What do you want to work on?') #LIFT database
        ui.Label(self.frame, text=text, font='title', column=0, row=0)
        optionlist=[('New',_("Start work on a new language"))]
        optionlist+=[('Team',_("Get a project from your team (GitHub)"))]
        optionlist+=[('Clone',_("Copy work from a USB drive"))]
        filenamelist=file.getfilenames()
        if filenamelist:
            optionlist+=[(f,self.displayname(f)) for f in filenamelist]
            self.other=_("Select another database on my computer") #use later
        else:
            self.other=_("Select a database on my computer") #use later
        optionlist+=[('Other',self.other)]
        optionlist+=[('Demo',_("Make a demo database to try out {azt}"
                                ).format(azt=self.program.name))]
        buttonFrame1=ui.ScrollingButtonFrame(self.frame,
                                optionlist=optionlist,
                                command=self.setfilename,
                                window=self,
                                column=0, row=1,
                                bsticky='ew',
                                sticky=''
                                )
        # make mediadir look for *.git
        ui.Label(self.frame, image=self.program.theme.photo['small'],
                # text=text, font='title', compound='top',
                column=1, row=1, ipadx=20)
        # if hasattr(self.program.taskchooser,'splash'):
        try:
            self.program.taskchooser.splash.withdraw()
        except Exception:
            pass
        self.wait_window(self)


class Settings(object):
    def __init__(self, program):
        self.program = program
        self.program.ui_settings = self
    def getinterfacelang(self,event=None):
        log.info(_("Asking for interface language..."))
        options=[{'code':i,'name':self.program.settings.languagenames[i]}
                for i in self.program.interfacelangs]
        log.info(_("asking with these options: {options}").format(options=options))
        _option_dialog(self.program.mainwindow,
                       title=_('Select Interface Language'),
                       text=_('What language do you want {name} '
                              'to address you in?').format(name=self.program.name),
                       optionlist=options,
                       command=self.program.settings.interfacelangwrapper,
                       scrolling=False)
    def dialogparent(self):
        """These dialogs normally launch from a live task, but some (e.g.
        analysis-language naming in the new-project flow) fire with
        program.task=None — fall back to the main window, then the root."""
        task=getattr(self.program,'task',None)
        return (getattr(task,'ui',None) if task else None) \
                or getattr(self.program,'mainwindow',None) \
                or self.program.tk_root
    def setanalangname(self, name):
        """Name the analysis language, or clear the name if given nothing.

        EXTRACTED FROM THE DIALOG 2026-09-15 so the status line can call it
        directly. `getanalangname` still exists and still works — it now
        submits through this — but the common route is the line itself:
        "Studying <name>", where the name is a text field opened in place
        (the settings-prompts-in-one-window item).

        Clearing is deliberate and was already the dialog's behaviour: an
        empty answer deletes both the display name and the stored one, and
        `langnames()` then re-derives the fallback ("Language with code
        [xyz]"), so there is no way to end up with a language named "".
        """
        analang=self.program.params.analang()
        if name:
            self.program.settings.languagenames[analang]=name
            #This stores to file:
            setnesteddictobjectval(self.program.settings,'adnlangnames',
                                   name,analang)
        else:
            if analang in self.program.settings.languagenames:
                del self.program.settings.languagenames[analang]
            if analang in self.program.settings.adnlangnames:
                del self.program.settings.adnlangnames[analang]
            self.program.settings.langnames([analang]) #refreshes w/above
        self.program.settings.storesettingsfile()
        self.program.mainwindow.status.updateanalang() #ui

    def getanalangname(self,event=None):
        log.info(_("this sets the language name"))
        def submit(event=None):
            self.setanalangname(namevar.get())
            window.destroy()
        window=ui.Window(self.dialogparent(),title=_('Enter Analysis Language Name'))
        curname=self.program.settings.languagenames[self.program.params.analang()]
        defaultname=_("Language with code [{code}]").format(code=self.program.params.analang())
        t=_("How do you want to display the name of {name}").format(name=curname)
        namevar=ui.StringVar()
        log.info(f"{curname} = {defaultname}? {curname == defaultname}")
        if curname != defaultname:
            t+=_(", with ISO 639-3 code [{code}]").format(code=self.program.params.analang())
            namevar.set(curname)
        t+='?' # _("Language with code [{}]").format(xyz)
        ui.Label(window.frame,text=t,row=0,column=0,sticky='e',columnspan=2)
        name = ui.EntryField(window.frame,text=namevar,
                            row=1,column=0,
                            sticky='e')
        name.focus_set()
        name.bind('<Return>',submit)
        ui.Button(window.frame,text=_('OK'),cmd=submit,row=1,column=1,sticky='w')
    def getanalang(self,event=None):
        if len(self.program.db.analangs) <2: #The user probably wants to change display.
            self.getanalangname()
            return
        log.info(_("this sets the language"))
        if self.program.db.analangs is None:
            window=ui.Window(self.dialogparent(),title=_('Select Analysis Language'))
            ui.Label(window.frame,
                          text=_('Error: please set Lift file first! ({file})').format(
                          file=self.program.db.filename)
                          ).grid(column=0, row=0)
        else:
            langs=[{'code':lang,
                    'name':self.program.settings.languagenames[lang]}
                   for lang in self.program.db.analangs]
            _option_dialog(self.dialogparent(),
                           title=_('Select Analysis Language'),
                           text=_('What language do you want to analyze?'),
                           optionlist=langs,
                           command=self.program.settings.setanalang,
                           scrolling=False, row=4)
    def getglosslang(self,event=None):
        langs=list()
        for lang in set(self.program.db.glosslangs)|set(
                                            self.program.settings.glosslangs[1:]):
            langs.append({'code':lang,
                            'name':self.program.settings.languagenames[lang]})
        if self.program.settings.glosslangs.lang2():
            langs.append({'code':None,
                    'name':_('just use {name}').format(name=self.program.settings.languagenames[
                                    self.program.settings.glosslangs.lang2()])})
        _option_dialog(self.dialogparent(),
                       title=_('Select Gloss Language'),
                       text=_('What Language do you want to use for glosses?'),
                       optionlist=langs,
                       command=self.program.settings.setglosslang,
                       scrolling=False, row=4)
    def getglosslang2(self,event=None):
        langs=list()
        for lang in set(self.program.db.glosslangs)|set(self.program.settings.glosslangs[:1]):
            if lang == self.program.settings.glosslangs[0]:
                continue
            langs.append({'code':lang,
                            'name':self.program.settings.languagenames[lang]})
        langs.append({'code':None,
                    'name':_('just use {name}').format(name=self.program.settings.languagenames[
                                    self.program.settings.glosslangs.lang1()])})
        _option_dialog(self.dialogparent(),
                       title=_('Select Second Gloss Language'),
                       text=_('What other language do you want to use for glosses?'),
                       optionlist=langs,
                       command=self.program.settings.setglosslang2,
                       scrolling=False, row=4)
    def getcvt(self,event=None):
        log.debug(_("Asking for check cvt/type"))
        cvts=[]
        x=0
        tdict=self.program.params.cvtdict()
        for cvt in tdict:
            if cvt in ['CV','VC'] and getattr(self.program.task,'is_sort_task',False):
                continue
            cvts.append({})
            cvts[x]['name']=tdict[cvt]['pl']
            cvts[x]['code']=cvt
            x+=1
        return _option_dialog(self.dialogparent(),
                              title=_('Select Check Type'),
                              text=_('What part of the sound system do you '
                                     'want to work with?'),
                              optionlist=cvts,
                              command=self.program.settings.setcvt,
                              scrolling=False)
    def getps(self,event=None):
        log.info(_("Asking for ps..."))
        if hasattr(self,'additionalps') and self.program.settings.additionalps is not None:
            pss=self.program.db.pss+self.program.settings.additionalps
        else:
            pss=self.program.db.pss
        # "All": every ps sorts together (segmental sorting; tone stays by ps)
        if self.program.params.cvt() in ('C','V'): # C/V only, first (Kent 2026-12-02)
            pss=[(self.program.settings.ALL_PS,_("All"))]+list(pss)
        _option_dialog(self.dialogparent(),
                       title=_('Select Lexical Category'),
                       text=_('What lexical category do you '
                              'want to work with (Part of speech)?'),
                       optionlist=pss,
                       command=self.program.settings.setps)
    def getprofile(self,event=None,**kwargs):
        log.info(_("Asking for profile..."))
        # self.refreshattributechanges()
        ps=self.program.slices.ps()
        if not ps:
            text=(_("No Grammatical Category? ")+""
                    f" ({list(self.program.profiles.profilesbysense)})")
            ErrorNotice(text, parent=self.program.task, wait=True)
        elif self.program.profiles.profilesbysense[ps] is None: #likely never happen...
            text=_('Error: please set Grammatical category with profiles '
                    'first! (not {ps})').format(ps=ps)
            ErrorNotice(text, parent=self.program.task, wait=True)
        else:
            profilecounts=self.program.slices.valid()
            profilecountsAdHoc=self.program.slices.adhoccounts()
            profiles=self.program.status.profiles(**kwargs)
            if profilecountsAdHoc:
                adhocdict=self.program.slices.adhoc()
                profilecounts.update(profilecountsAdHoc)
                if ps in adhocdict:
                    profiles+=self.program.slices.adhoc()[ps].keys()
            profiles=dict.fromkeys(profiles)
            if not profiles:
                log.error(_("No profiles of {type} type found!").format(type=kwargs))
            # log.info("count types: {}, {}".format(type(profilecounts),
            #                                         type(profilecountsAdHoc)))
            window=ui.Window(self.dialogparent(),title=_('Select Syllable Profile'))
            ui.Label(window.frame, text=_('What ({ps}) syllable profile do you '
                                    'want to work with?').format(ps=ps)
                                    ).grid(column=0, row=0)
            profile_list=list(profiles)
            display_items=[f"{x} ({profilecounts[(x,ps)]})"
                            if (x,ps) in profilecounts else str(x)
                            for x in profile_list]
            listframe=ui.Frame(window.frame, row=1, column=0, sticky='nsew')
            def on_select(event=None):
                sel=listbox.curselection()
                if not sel:
                    return
                self.program.settings.setprofile(profile_list[sel[0]], window=window)
            listbox=ui.ListBox(listframe,
                                optionlist=display_items,
                                command=on_select,
                                font='default',
                                height=min(25, max(5, len(profile_list))),
                                width=40,
                                row=0, column=0, sticky='nsew')
            sb=ui.Scrollbar(listframe, orient='vertical',
                            command=listbox.yview,
                            row=0, column=1)
            listbox.config(yscrollcommand=sb.set)
            window.wait_window(window)
    # ── The second-form field chooser: DELETED 2026-09-29 ─────────────────
    # `getsecondformfieldN`, `getsecondformfieldV`, `getcustomsecondformfield`
    # and `getsecondformfield` stood here, three windows deep for one value:
    # pick from the database's fields, or "other" for the defaults, or
    # "custom" to type a name. Nothing had called any of them since the
    # settings pane stopped defining the field as a side effect of drawing
    # itself (2026-09-17).
    #   What replaced them is `StatusFrame.assure_second_forms`, which opens
    # the field IN PLACE on the settings pane. Kent, 2026-09-15: "in the
    # current paradigm, it would make more sense for getsecondformfield to
    # simply mark the appropriate settings label as 'edit', rather than
    # keeping the old dialog just for this." An editable combo is all three
    # old windows at once — the existing names are offered, and anything
    # else can be typed.
    #   Plan 7 of the second-form flags audit; the whole cluster
    # was a closed call graph with no entry point from the rest of the app.
    def getmulticheckscope(self,event=None):
            log.info(_("Asking for multicheckscope..."))
            cvts=[[i] for i in self.program.params.cvts()]
            cvts.remove(['T'])
            cvtsdone=cvts[:]
            for j in cvts[:2]+[[i[0] for i in cvts[:2]]]:
                cvtsdone+=[j+i for i in cvts
                            if i[0] not in j
                            if set(j+i) not in [set(i) for i in cvtsdone]]
            cvtsdone+=[[i[0] for i in cvts]]
            options=[{'code':opt,
                    'name':unlist([self.program.params.cvtdict()[i]['pl'] for i in opt])
                    }
                    for opt in cvtsdone
                    ]
            for opt in options:
                if len(opt['code']) == 1:
                    opt['name']=_("{kinds} (only)").format(kinds=opt['name'])
            _option_dialog(self.dialogparent(),
                           title=_('Select Scope of Checks'),
                           text=_('What kinds of checks to you want to run?'),
                           optionlist=options,
                           command=self.program.settings.setmulticheckscope)
    def cvtstodoprose(self,cvtstodo=None):
        # ONE answer, whoever is asked. This read `self.cvtstodo`, which only
        # exists on this object after a choice was made here; it never ran
        # until the multi-check flag was fixed (2026-10-14), and then
        # crashed every multi-check report page: "'Settings' object has no
        # attribute 'cvtstodo'". It also ignored the list it was given.
        if not cvtstodo:
            cvtstodo=(getattr(self.program.task,'cvtstodo',None)
                        or getattr(self,'cvtstodo',None)
                        or ['V'])
        output=[]
        for cvt in cvtstodo:
            output+=[self.program.params.cvtdict()[cvt]['pl']]
        return output
    # `secondfieldnames` DELETED 2026-09-29 with the chooser it called. Its
    # own docstring asked "Not called anywhere?" — correct. It also indexed
    # `secondformfield` directly, which is the read that a stored `<unset>`
    # fools; `secondformfieldset()` is the predicate now.
    def getbuttoncolumns(self,event=None):
        log.info(_("Asking for number of button columns..."))
        _option_dialog(self.dialogparent(),
                       title=_('Select Button Columns'),
                       text=_('How many columns do you want to use for '
                              'the sort buttons?'),
                       optionlist=list(range(1,4)),
                       command=self.program.settings.setbuttoncolumns,
                       scrolling=False,
                       wait=True)
    def getmaxslice(self,event=None):
        log.info(_("Asking for words per page (syllable slice size)..."))
        _option_dialog(self.dialogparent(),
                       title=_('Select Words Per Page'),
                       text=_('How many words per page when sorting syllables? '
                              'Fewer = each page appears faster, but more pages; '
                              'more = fewer pages. Tune to this machine.'),
                       optionlist=[15,30,50,75,100,150,200,300],
                       command=self.program.settings.setmaxslice,
                       scrolling=False, # match the working getbuttoncolumns (ListBox);
                       wait=True)       # ScrollingListBox showed no options
    def getmaxpss(self,event=None):
        _option_dialog(self.dialogparent(),
                       title=_('Select Maximum Number of Lexical Categories'),
                       text=_('How many lexical categories to report (2 = Noun and Verb) ?'),
                       optionlist=list(range(1,10)),
                       command=self.program.settings.setmaxpss,
                       wait=True)
    def getmaxprofiles(self,event=None):
        _option_dialog(self.dialogparent(),
                       title=_('Select Maximum Number of Syllable Profiles'),
                       text=_('How many syllable profiles to report?'),
                       optionlist=list(range(1,10)),
                       command=self.program.settings.setmaxprofiles,
                       wait=True)
    def setSdistinctions(self):
        def notice(changed):
            def confirm():
                ok.value=True
                w.destroy()
            ti=_("Important Notice!")
            w=ui.Window(self.program.task,title=ti)
            til=ui.Label(w.frame,text=ti,font='title')
            til.grid(row=0,column=0)
            t=_("You are changing segment interpretation "
            "settings in a way that could cause you problems: ")
            d=[x for x in changed.keys()
                                            if changed[x][1] is False]
            if len(d) >0:
                t+=_("\n=> You are no longer distinguishing {items}.").format(
                                    items=unlist([x.replace('wd','#') for x in d]))
            i=[y for y in changed.keys() if changed[y][1] is not False]
            if len(i) >0:
                t+=_("\n=> Your interpretation of {items} changed.").format(
                                                            items=unlist(i))
            t+=_("\nHere is the full info, in form setting: (from, to): {changed}."
                    "").format(changed=changed)
            t+=_("\n\nAnywhere you have sorted a group based on your "
            "old interpretation settings, you should sort/verify "
            "that data again, as there is a possiblity that "
            "you have mixed unrelated groups.").format(changed=changed)
            ui.Label(w.frame,text=t,wraplength=int(
                        self.program.task.frame.winfo_screenwidth()/2)).grid(row=1,column=0)
            for n,ps in enumerate(self.program.slices.pss()):
                i=[x for x in self.program.slices.profiles(ps)
                                    if set(d).intersection(set(x))]
                if i:
                    p=_("{ps} Profiles to check: {profiles}").format(ps=ps,profiles=i)
                    log.info(p)
                    l=ui.Label(w.frame,text=p,row=2+n,column=0)
                    l.wrap()
            ok=Object(value=False)
            b=ui.Button(w.frame,text=_("OK, go ahead"), command=confirm)
            b.grid(row=1,column=1)
            w.wait_window(w)
            return ok.value
        def submitform():
            def undo(changed):
                for s in changed:
                    if s in self.program.profiles.distinguish:
                        if self.program.profiles.distinguish[s]==changed[s][1]:
                            self.program.profiles.distinguish[s]=changed[s][0] #(oldvar,newvar):
                        else:
                            log.error(_("Changed to value ({new}) doesn’t match "
                            "current setting for ‘{setting}’: {current}").format(new=changed[s][1],
                                                        setting=s,current=self.distinguish[s]))
                    elif s in self.program.profiles.interpret:
                        if self.program.profiles.interpret[s]==changed[s][1]:
                            self.program.profiles.interpret[s]=changed[s][0] #(oldvar,newvar):
                        else:
                            log.error(_("Changed to value ({new}) doesn’t match "
                            "current setting for ‘{setting}’: {current}").format(new=changed[s][1],
                                                        setting=s,current=self.interpret[s]))
            r=True #only false if changes made, and user exits notice
            changed={}
            for typ in ['distinguish', 'interpret']:
                for s in getattr(self.program.settings,typ):
                    if s in options.vars: # and s in getattr(self.program.settings,typ):
                        newvar=options.vars[s].get()
                        oldvar=getattr(self.program.settings,typ)[s]
                        if oldvar != newvar:
                            changed[s]=(oldvar,newvar)
                            getattr(self.program.settings,typ)[s]=newvar
            # log.debug('self.distinguish: {}'.format(self.program.profiles.distinguish))
            # log.debug('self.interpret: {}'.format(self.program.profiles.interpret))
            if changed:
                # log.info('There was a change; we need to redo the analysis now.')
                log.info(_('The following changed (from,to): {changed}').format(changed=changed))
                r=notice(changed)
                if r:
                    self.program.task.runwindow.on_quit()
                    self.program.settings.storesettingsfile(setting='profiledata')
                    self.program.restart()
                else:
                    undo(changed)
            else:
                self.program.task.runwindow.on_quit()
        def buttonframeframe(s):
            f=ui.Frame(self.program.task.runwindow.scroll.content,
                        row=options.get('r'),
                        column=options.get('c'),
                        sticky='ew', padx=options.padx, pady=options.pady)
            bffl=ui.Label(f,text=textdict[s],justify=ui.LEFT,
                            anchor='c',
                            row=1,column=0,
                            sticky='ew',
                            padx=options.padx,
                            pady=options.pady)
            bffl.wrap()
            for opt in optdict[s]:
                bffrb=ui.RadioButtonFrame(f,
                                        horizontal=True,
                                        variable=options.vars[s],
                                        optionlist=optdict[s],
                                        row=1,column=1)
            options.next('r')
        def exsframe(x):
            text=_("In your data, {item} includes {examples}").format(item=x,examples=', '.join(exsdict[x]))
            f=ui.Frame(self.program.task.runwindow.scroll.content,
                        row=options.get('r'),
                        column=options.get('c'),
                        sticky='ew')
            bffl=ui.Label(f,text=text,
                            font='read',
                            anchor='c',
                            row=1,column=options.column,
                            sticky='ew',
                            padx=options.padx,
                            pady=options.pady)
            bffl.wrap()
            options.next('r')
        self.program.task.getrunwindow()
        self.program.profiles.checkinterpretations()
        analang=self.program.params.analang()
        options=Options(r=0,padx=50,pady=0,c=0,vars={},frames={})
        for s in self.program.profiles.distinguish: #Should be already set.
            options.vars[s] = ui.BooleanVar()
            options.vars[s].set(self.program.profiles.distinguish[s])
        for s in self.program.profiles.interpret: #This should already be set, even by default
            options.vars[s] = ui.StringVar()
            options.vars[s].set(self.program.profiles.interpret[s])
        """Page title and instructions"""
        self.program.task.runwindow.title(_("Set Parameters for Segment Interpretation"))
        mwframe=self.program.task.runwindow.frame
        title=_("Interpret {lang} Segments"
                ).format(lang=self.program.settings.languagenames[analang])
        titl=ui.Label(mwframe,text=title,font='title',
                justify=ui.LEFT,anchor='c',
                row=options.get('r'), column=options.get('c'),
                sticky='ew', padx=options.padx, pady=10)
        options.next('r')
        text=_("Here you can view and set parameters that change how {name} "
        "interprets {lang} segments (consonant and vowel glyphs/characters)"
                ).format(name=self.program.name,lang=self.program.settings.languagenames[analang])
        instr=ui.Label(mwframe,text=text,justify=ui.LEFT,anchor='c',
                    row=options.get('r'), column=options.get('c'),
                    sticky='ew', padx=options.padx, pady=options.pady)
        instr.wrap()
        """The rest of the page"""
        self.program.task.runwindow.scroll=ui.ScrollingFrame(mwframe,row=2,column=0)
        # log.debug('self.distinguish: {}'.format(self.program.profiles.distinguish))
        # log.debug('self.interpret: {}'.format(self.program.profiles.interpret))
        """I considered offering these to the user conditionally, but I don't
        see a subset of them that would only be relevant when another is
        selected. For instance, a user may NOT want to distinguish all Nasals,
        yet distinguish word final nasals. Or CG sequences, but not other G's
        --or distinguish G, but leave as CG (≠C). So I think these are all
        independent boolean selections."""
        if analang in self.program.db.s:
            vars=[k for k in self.program.db.s[analang].keys()
                    if not 'dg' in k
                    if not 'tg' in k
                    if not 'qg' in k
                    ]
            log.info(_("Variable keys to check: {vars}").format(vars=vars))
        else:
            # Both windows are hidden at this point (getrunwindow withdrew the
            # task window), and the half-built run window is not worth revealing,
            # so hand the screen back the way JoinUFgroups' no-groups branch
            # does: on_quit → runwindowcleanup → deiconify the task window.
            # Returning without this leaves NO window once the notice is closed.
            self.program.task.runwindow.on_quit()
            ErrorNotice(_("Something happened! "
                        "(language not keyed in segment dictionary)"))
            return
        exsdict={}
        for var in vars:
            # log.info("Getting examples of {}".format(var))
            exsdict[var]=self.program.db.s[analang][var]
            if var in self.program.profiles.polygraphs[analang]:
                exsdict[var]+=[k for k,v in
                        self.program.profiles.polygraphs[analang][var].items()
                        if self.program.profiles.polygraphs[analang][var][k]
                                ]
            # log.info("Examples of {}: {}".format(var,exsdict[var]))
        textdict={'ʔ':_('Distinguish glottal stops (ʔ) '
                        'initially and medially?'),
                'ʔwd':_('Distinguish glottal stops word finally (ʔ#)?'),
                'N':_('Distinguish Nasals (N) initially and medially?'),
                'Nwd':_('Distinguish Nasals word finally (N#)?'),
                'NC':_('How to interpret Nasal-Consonant (NC) sequences?'),
                'D':_('Distinguish likely depressor consonants (D) '
                        'initially and medially?'),
                'Dwd':_('Distinguish likely depressor consonants word finally '
                        '(D#)?'),
                'G':_('Distinguish Glides (G) initially and medially?'),
                'Gwd':_('Distinguish Glides word finally (G#)?'),
                'CG':_('How to interpret Consonant-Glide (CG) sequences?'),
                'S':_('Distinguish Non-Nasal/Glide Sonorants (S) '
                        'initially and medially?'),
                'Swd':_('Distinguish Non-Nasal/Glide Sonorants word finally '
                        '(S#)?'),
                'CS':_('How to interpret Consonant-Sonorant (CS) sequences?'),
                'VN':_('How to interpret Vowel-Nasal (VN) sequences? '
                        '(after NC interpretation above)'),
                'VV':_('How to interpret the *same* vowel letter twice '
                        'in a row (VV)? ')
                }
        optdict={'ʔ':[(True,'ʔ≠C'),(False,'ʔ=C')],
                'ʔwd':[(True,'ʔ#≠C#'),(False,'ʔ#=C#')],
                'N':[(True,'N≠C'),(False,'N=C')],
                'Nwd':[(True,'N#≠C#'),(False,'N#=C#')],
                'NC':[('NC','NC=NC (≠C, ≠CC)'),
                        ('C','NC=C (≠NC, ≠CC)'),
                        ('CC','NC=CC (≠NC, ≠C)')
                        ],
                'D':[(True,'D≠C'),(False,'D=C')],
                'Dwd':[(True,'D#≠C#'),(False,'D#=C#')],
                'G':[(True,'G≠C'),(False,'G=C')],
                'Gwd':[(True,'G#≠C#'),(False,'G#=C#')],
                'CG':[('CG','CG=CG (≠C, ≠CC)'),
                        ('C','CG=C (≠CG, ≠CC)'),
                        ('CC','CG=CC (≠CG, ≠C)')],
                'S':[(True,'S≠C'),(False,'S=C')],
                'Swd':[(True,'S#≠C#'),(False,'S#=C#')],
                'CS':[('CS','CS=CS (≠C, ≠CC)'),
                        ('C','CS=C (≠CS, ≠CC)'),
                        ('CC','CS=CC (≠CS, ≠C)')],
                'VN':[('VN','VN=VN (≠Ṽ)'), ('Ṽ','VN=Ṽ (≠VN)')],
                'VV':[('VV','VV=VV (≠V)'), ('V','VV=V (≠VV)')]
                }
        exsframe('C')
        for var in [i for i in vars if i not in ['C','V','VN']
                                    if i in exsdict and exsdict[i]]:
            # log.info("Doing var {}".format(var))
            exsframe(var)
            todo=[i for i in textdict if var in i]
            # log.info("Doing vars {}".format(todo))
            for var in todo:
                buttonframeframe(var)
        exsframe('V')
        todo=[i for i in textdict if 'V' in i]
        for v in todo:
            buttonframeframe(v)
        """Submit button, etc"""
        self.program.task.runwindow.frame2d=ui.Frame(mwframe,
                                        row=3,
                                        column=options.get('c'),
                                        sticky='e', padx=options.padx,
                                        pady=options.pady)
        sub_btn=ui.Button(self.program.task.runwindow.frame2d, text=_('Use these settings'),
                          command = submitform,
                          row=0,column=1,sticky='nw',
                          pady=options.pady)
        nbtext=_("If you make changes, this button==> \nwill "
                "restart the program to reanalyze your data.")
        sub_nb=ui.Label(self.program.task.runwindow.frame2d, text = nbtext,
                        anchor='e',
                        row=0,column=0,sticky='e',
                        pady=options.pady)
        # getrunwindow() (no msg) created the window WITHDRAWN and withdrew the
        # task window, so this waitdone() has no active wait to reveal through —
        # a no-op. This method is a menu command: it returns straight to the
        # event loop, so NOTHING downstream reveals the page it just built, and
        # the app is left with no window at all until guardvisible fires.
        self.program.task.runwindow.waitdone()
        if not self.program.task.runwindow.exitFlag.istrue():
            self.program.task.runwindow.deiconify()
            self.program.task.runwindow.update_idletasks()
    def getexamplespergrouptorecord(self):
        log.info(_("this sets the number of examples per group to record"))
        self.npossible=[
            {'code':1,'name':_("1 - Bare minimum, just one per group")},
            {'code':5,'name':_("5 - Some, but not all, of most groups")},
            {'code':100,'name':_("100 - All examples in most databases")},
            {'code':1000,'name':_("1000 - All examples in VERY large databases")}
                        ]
        title=_('Select Number of Examples per Group to Record')
        window=ui.Window(self.dialogparent(), title=title)
        text=_("The {name} tone report splits sorted data into "
                "draft underlying tone melody groups. "
                # ", with distinct values for each of your tone frames. This "
                # "exhaustively finds differences between groups of lexical "
                # "senses, but often "
                # "misses similarities between groups, which might be "
                # "distinguished only because a single word was skipped or sorted "
                # "incorrectly.\n\n"
                "Even before a linguist has been able to evaluate these "
                "groups, it may be helpful to record your sorted data. "
                "{name} can give you a window for each lexicon sense in a tone "
                "group, with a record button for each sorted sense-frame "
                "combination. "
                "\n\nThose "
                "windows will be presented to the user from one tone report "
                "group after "
                "another, until all groups have had one page presented. Then "
                "{name} will "
                "repeat this process, until it has done a number of "
                "rounds equal to the number selected below. "
                # "\n\nIf a "
                # "group has fewer examples than this number, that group will be "
                # "skipped once done. "
                "\nPicking a larger number could delay opening "
                "the recording window; picking a smaller number could mean "
                "data not getting recorded. "
                "Up to how many examples do you want to record for each group?"
                "").format(name=self.program.name)
        t=ui.Label(window.frame, text=title, font='title',column=0, row=0)
        l=ui.Label(window.frame, text=text, justify='left',column=0, row=1)
        t.wrap()
        l.wrap()
        buttonFrame1=ui.ButtonFrame(window.frame,
                            optionlist=self.npossible,
                            command=self.program.settings.setexamplespergrouptorecord,
                            window=window,
                            column=0, row=4
                                )
        buttonFrame1.wait_window(window)
