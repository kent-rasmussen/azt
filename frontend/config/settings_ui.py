# coding=UTF-8
from utilities.i18n import _
from utilities import logsetup
log=logsetup.getlog(__name__)

import sys
import collections
# import re
# import datetime
# import tkinter as tk
from frontend import ui
from utilities.utilities import *
from io_put import lift
from utilities import file, htmlfns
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
import migration
import settings


from frontend.error_notice import ErrorNotice
from utilities.error_handler import notify_user

from backend.core.analysis import Analysis
from backend.core.sorting_engine import Sort


class SettingsUI(object):
    """UI methods for Settings — backend logic is in settings.Settings"""
    def interfacelangwrapper(self,choice=None,window=None):
        # log.info(f"going to set interface lang {choice}")
        if choice:
            self.program.interfacelang(choice) #change the UI *ONLY*; no object attributes
            self.set('interfacelang',choice,window) #set variable for the future
            self.langnames() #relocalize
            self.program.mainwindow.status.makeui()
            self.storesettingsfile() #>xyz.CheckDefaults.py
            #because otherwise, this stays as is...
            self.program.mainwindow.maketitle()
        else:
            return self.program.interfacelang()
    def askaboutpolygraphs(self,onboot=False):
        def nochanges():
            log.info(_("Trying to make no changes"))
            if not pgw.exitFlag.istrue():
                pgw.destroy()
            if foundchanges():
                log.info(_("Found changes, but not storing them; returning 1."))
                return 1
        decided={} #what the user chose, read after the wait (see below)
        def makechanges():
            log.info(_("Changes called for; like it or not, redoing analysis."))
            # DECIDE BEFORE DESTROYING. Under webview, destroy() releases the
            # wait_window below AT ONCE, and the code after it runs alongside
            # this handler: it ran the default "no changes" exit, found the
            # unsaved changes, reported that the user had exited, and the
            # program quit — while this handler went on to save and restart.
            # Two copies ended up running (Kent's log, 2026-10-13 11:21:24).
            decided['changes']=True
            pgw.destroy()
            if not foundchanges():
                log.info(_("User asked for changes to polygraph settings, but "
                        "no changes found."))
                return
            for lang in self.program.db.analangs:
                for pc in vars[lang]:
                    for pg in vars[lang][pc]:
                        self.program.profiles.polygraphs[lang][pc][pg]=vars[lang][pc][pg].get()
            self.storesettingsfile(setting='profiledata')
            self.program.restart()
        def foundchanges():
            for lang in vars:
                if lang not in self.program.profiles.polygraphs:
                    return True
                for pc in vars[lang]:
                    if pc not in self.program.profiles.polygraphs[lang]:
                        return True
                    for pg in vars[lang][pc]:
                        if pg not in self.program.profiles.polygraphs[lang][pc]:
                            return True
                        v=vars[lang][pc][pg].get()
                        if self.program.profiles.polygraphs[lang][pc][pg]!=v:
                            return True
            log.info(_("No changes found to polygraph settings, continuing."))
        oktext=_("OK")
        azt=self.program.name
        if onboot:
            nochangetext=_("Exit {azt} with no changes").format(azt=self.program.name)
        else:
            nochangetext=_("Exit with no changes")
        log.info(_("Asking about Digraphs and Trigraphs!"))
        titlet=_("{azt} Digraphs and Trigraphs").format(azt=self.program.name)
        hasdata=self.program.profiles.checkforpolygraphsindata()
        #From wherever this is opened, it should withdraw and deiconify that
        pgw=ui.Window(self.program.mainwindow,title=titlet,exit=False)
        t=_("Which of the following letter sequences from your data "
            "refer to a single sound?")
        log.info(_("working with db.analangs: {analangs} and params.analang: {analang}")
                .format(analangs=self.program.db.analangs, analang=self.program.params.analang()))
        lnames=[self.languagenames[y] for y in set(
                    self.program.db.analangs+[self.program.params.analang()]
                                                )]
        if len(lnames)>1:
            t+=(_(" (Answer for each of {names}.)").format(names=unlist(lnames)))
        else:
            t+=(_(" (in {names})").format(names=unlist(lnames)))
        row=0
        title=ui.Label(pgw.frame,text=titlet, font='title',
                        column=0, row=row
                        )
        title.wrap()
        row+=1
        b=ui.Button(pgw.frame,text=nochangetext,command=nochanges,
                    column=0, row=row, sticky='e')
        row+=1
        instr=ui.Label(pgw.frame,text=t,
                        column=0, row=row
                        )
        instr.wrap()
        t=_("If you expect one (already in your data) that isn’t listed "
            "here, please click here to Email me, and I can add it.")
        row+=1
        t2=ui.Label(pgw.frame,text=t,column=0, row=row)
        eurl='mailto:{}?subject=New trigraph or digraph to add (today)'.format(
                                                            self.program.Email)
        t2.bind("<Button-1>", lambda e: openweburl(eurl))
        if hasdata:
            t=_("Making changes will restart {name} and trigger another syllable profile analysis. \n"
                "If you don’t want that, click ‘{btn}’.").format(name=self.program.name, btn=nochangetext)
        else:
            t=_("\n*** There don’t seem to be any possible digraphs or trigraphs "
                "in your data ***\n")
        row+=1
        t3=ui.Label(pgw.frame,text=t,column=0, row=row)
        helpurl='{}/POLYGRAPHS.md'.format(self.program.docsurl,self.program.Email)
        t=_("See {url} for further instructions.").format(url=helpurl)
        row+=1
        t4=ui.Label(pgw.frame,text=t,column=0, row=row)
        t4.bind("<Button-1>", lambda e: openweburl(helpurl))
        if not hasattr(self.program.profiles,'polygraphs'):
            self.program.profiles.polygraphs={}
        vars={}
        row+=1
        scroll=ui.ScrollingFrame(pgw.frame, row=row, column=0)
        srow=0
        ncols=4 # increase this for wider window
        for lang in self.program.db.analangs:
            if lang not in self.program.profiles.polygraphs:
                self.program.profiles.polygraphs[lang]={}
            srow+=1
            title=ui.Label(scroll.content,text=self.languagenames[lang],
                                                        font='read')
            title.grid(column=0, row=srow, columnspan=ncols)
            vars[lang]={}
            # log.info("sclasses: {}".format(self.program.db.s[lang]))
            for sclass in [sc for sc in self.program.db.s[lang] #Vtg, Vdg, Ctg, Cdg, etc
                                if ('dg' in sc or 'tg' in sc or 'qg' in sc)]:
                pclass=sclass.replace('dg','').replace('tg','').replace('qg','')
                if pclass not in self.program.profiles.polygraphs[lang]:
                    self.program.profiles.polygraphs[lang][pclass]={}
                if pclass not in vars[lang]:
                    vars[lang][pclass]={}
                if len(self.program.db.s[lang][sclass])>0:
                    srow+=1
                    header=ui.Label(scroll.content,
                    text=sclass.replace('dg',' (digraph)').replace(
                                        'tg',' (trigraph)').replace(
                                        'qg',' (quatregraph)')+': ')
                    header.grid(column=0, row=srow)
                col=1
                # log.info("pgs: {}".format(self.program.db.s[lang][sclass]))
                for pg in self.program.db.s[lang][sclass]:
                    vars[lang][pclass][pg] = ui.BooleanVar()
                    vars[lang][pclass][pg].set(
                                    self.program.profiles.polygraphs[lang][pclass].get(pg,True))
                    cb=ui.CheckButton(scroll.content, text = pg, #.content
                                        variable = vars[lang][pclass][pg],
                                        onvalue = True, offvalue = False,
                                        )
                    cb.grid(column=col, row=srow,sticky='nsew')
                    if col<= ncols:
                        col+=1
                    else:
                        col=1 #not header
                        srow+=1
        if hasdata:
            row+=1
            b=ui.Button(pgw.frame,text=oktext,command=makechanges, width=15,
                    column=0, row=row, sticky='e',padx=15)
        pgw.wait_window(pgw)
        if decided.get('changes'):
            return #OK was chosen: makechanges saves and restarts; not an exit
        if not self.program.taskchooser.exitFlag.istrue():
            return nochanges() #this is the default exit behavior
    def notifyuserofextrasegments(self):
        analang=self.program.db.analang
        if analang not in self.program.db.segmentsnotinregexes:
            return
        invalids=self.program.db.segmentsnotinregexes[analang]
        ninvalids=len(invalids)
        extras=list(dict.fromkeys(invalids).keys())
        if ninvalids >10 and analang != 'en':
            text=_("Your {lang} database has the following symbols, which are "
                "excluding {count} words from being analyzed: \n{symbols}") \
                .format(lang=analang,count=ninvalids,symbols=extras)
            title=_("More than Ten Invalid Characters Found!")
            self.warning=ErrorNotice(text,title=title)
    def statusisup(self):
        """Use this for when a setting should ignore status frame updates"""
        from frontend.ui_shell import StatusFrame
        return (hasattr(self.program,'mainwindow') and
                hasattr(self.program.mainwindow,'status') and
                type(self.program.mainwindow.status) is StatusFrame)
    def set(self,attribute,choice,window=None,refresh=True):
        #Normally, pass the attribute through the button frame,
        #otherwise, don't set window (which would be destroyed)
        #Set refresh=False (or anything but True) to not redo the main window
        #afterwards. Do this to save time if you are setting multiple variables.
        log.info(_("Setting {attr} variable with value: {val} ({old})").format(
                attr=attribute,val=choice,
                old=getattr(self,attribute,"Not Present")))
        if window is not None:
            window.destroy()
        if not hasattr(self,attribute) or getattr(self,attribute) != choice: #only set if different
            setattr(self,attribute,choice)
            if hasattr(self, 'ui_vars') and attribute in self.ui_vars:
                self.ui_vars[attribute].set(str(choice))
            self.attrschanged.append(attribute)
            """If there's something getting reset that shouldn't be, remove it
            from self.defaultstoclear[attribute]"""
            self.cleardefaults(attribute)
            if attribute in ['analang',  #do the last two cause problems?
                                'interpret','distinguish']:
                # self.reloadprofiledata()
                log.info(_("**Changed {attr}; should restart!**").format(attr=attribute))
            elif refresh == True:
                self.refreshattributechanges()
        else:
            log.debug(_("No change: {attr} == {val}").format(attr=attribute,val=choice))
    def _refuse_unset_field(self,ps,choice):
        """True if `choice` is the display placeholder, not an answer.

        THE FIELD THAT OFFERS FREE TEXT WILL HAND YOU ANYTHING. The second
        form line is `editable=True, allow_new=True` — deliberately, since a
        field name the database has never seen is a perfectly good answer —
        and committing it without choosing (clicking away commits it) passes
        the placeholder `fieldsvalue` was SHOWING. That reached
        `project.json` as `"Verb": "<unset>"`, where it read as a defined
        value to every guard that tested presence. Refused at the setter, so
        no caller can store it however it got there."""
        if str(choice).strip() in ('', self.UNSETFIELD):
            log.info("declining to store %r as the %s second form field: "
                     "that is the placeholder shown when there is none",
                     choice, ps)
            return True
        return False

    def _checknames_follow_the_field(self):
        """A check named after a field must be rebuilt when the field is.

        THE RULE, not a plan item (the second-form flags audit):
        built once at startup is nonsense the moment a user renames the
        field. Naming the nominal field is what MAKES the `pl` check exist,
        and renaming it should relabel that check rather than leave it
        advertising a field nobody has.

        The check CODE is untouched either way — `pl` stays `pl` — so no
        stored verification code is affected by a rename. Only the name the
        user reads follows.

        Never raises: a settings change must not fail because a label could
        not be rebuilt."""
        try:
            self.program.params.rebuild_checknames()
        except Exception as e:
            log.info("could not rebuild check names after the field "
                     "changed (%r)", e)

    def _old_second_form_field(self,ps):
        """The field `ps`'s second forms were read from before a change, or
        None if there was none (unset, or the placeholder)."""
        try:
            if not self.secondformfieldset(ps):
                return None
        except Exception:
            return None
        return self.secondformfield.get(ps)

    def _note_data_left_in_old_field(self,ps,old,new):
        """Tell the user when a renamed second-form field leaves data behind.

        RENAMING ORPHANS THE OLD FIELD'S DATA, BY DESIGN (Kent, 2026-10-12:
        "a consequence of changing data forms. If someone changes from a field
        name with lots of data in it, we should probably post a note that they
        should convert that data manually, if they want to use it under the
        new field name"). Nothing is moved or deleted: the forms stay in the
        old LIFT field, and the app simply stops reading them as this
        category's second forms. So the user is told how many entries that is,
        and that converting them is theirs to do.

        Counted from each entry's already-loaded fields, so it reads nothing
        new and creates no field node. Never raises: a settings change must
        not fail because a count could not be made."""
        if not old or old == new:
            return 0
        try:
            analang=self.program.params.analang()
            n=0
            for entry in self.program.db.entries:
                field=getattr(entry,'fields',{}).get(old)
                if field is not None and field.textvaluebylang(analang):
                    n+=1
        except Exception as e:
            log.info("could not count data left in field %r (%r)", old, e)
            return None #UNKNOWN, not 0: 0 would read as a rename and move frames
        if n:
            log.info("second form field for %s changed %r → %r; "
                     "%d entries have data in %r", ps, old, new, n, old)
            text=_(
                "You changed the second form field for {ps} from ‘{old}’ to "
                "‘{new}’.\n\nEntries with data in ‘{old}’: {n}. That data is "
                "still there, but A−Z+T now reads {ps} second forms from "
                "‘{new}’ only. If you want to use the old data under ‘{new}’, "
                "you will need to convert it yourself."
                ).format(ps=ps, old=old, new=new, n=n)
            frames=self._frames_on_field(ps,old)
            if frames:
                # TWO FIELDS, NOT A RENAME: the old one still holds data, so
                # its frames stay with it (see _offer_to_move_frames).
                text+='\n\n'+_("Tone frames built on ‘{old}’ stay on it: "
                              "{frames}.").format(old=old,
                                                  frames=', '.join(frames))
            notify_user(text,
                title=_("Data left in ‘{old}’").format(old=old))
        return n

    def _frames_on_field(self,ps,field):
        """Names of `ps`'s tone frames built on the field called `field`."""
        try:
            frames=(self.program.toneframes or {}).get(ps,{}) or {}
            return [name for name,d in frames.items()
                    if isinstance(d,dict) and d.get('field') == field]
        except Exception:
            return []

    def _offer_to_move_frames(self,ps,old,new,left):
        """When it LOOKS like a rename, OFFER to move the tone frames.

        A frame names its FIELD, not the plural/imperative role (Kent,
        2026-10-13: "the frame needs to refer to the field name, not 'pl'"),
        and on a rename "that field name needs to be updated". But a rename
        and a switch to a second, deliberately different field are the same
        gesture here, so the app may not decide: "we can't just rename here.
        we can offer the user to ask for that, but don't just do it without
        the user's request" (Kent, same day).
          `left` is how many entries still have data in the old field
        (`_note_data_left_in_old_field`). Some: two fields, the frames stay,
        and that note already names them. None: it looks like a rename, so
        offer — a notice with a button that moves them on request. Unknown
        (None): say nothing. Returns the frames offered. Never raises."""
        if not old or not new or old == new or left or left is None:
            return []
        names=self._frames_on_field(ps,old)
        if not names:
            return []
        try:
            ErrorNotice(_(
                "‘{old}’ has no data left, so it may have been renamed to "
                "‘{new}’.\n\nThese tone frames are built on ‘{old}’: "
                "{frames}.\nIf ‘{new}’ is the same field under a new name, "
                "move them to it. If it is a different field, leave them: a "
                "frame that suits one field may not suit another."
                ).format(old=old,new=new,frames=', '.join(names)),
                title=_("Move tone frames to ‘{new}’?").format(new=new),
                button=(_("Move them to ‘{new}’").format(new=new),
                        lambda: self._move_frames_to_field(ps,old,new)))
        except Exception as e:
            log.info("could not offer to move tone frames (%r)", e)
        return names

    def _move_frames_to_field(self,ps,old,new):
        """Move `ps`'s tone frames from field `old` to field `new` — only ever
        on the user's request (see _offer_to_move_frames): the `field` value
        and the analysis-language key built from it (`<lang>_<field>`).
        Saves the frames when anything moved. Never raises."""
        moved=[]
        try:
            frames=(self.program.toneframes or {}).get(ps,{}) or {}
            for name,d in frames.items():
                if not isinstance(d,dict) or d.get('field') != old:
                    continue
                d['field']=new
                suffix='_'+old
                for key in [k for k in list(d) if k.endswith(suffix)]:
                    d[key[:-len(suffix)]+'_'+new]=d.pop(key)
                moved.append(name)
            if moved:
                log.info("on request, tone frames for %s moved from field "
                         "%r to %r: %s", ps, old, new, moved)
                self.program.toneframes.store()
        except Exception as e:
            log.info("could not move tone frames from %r to %r (%r)",
                     old, new, e)
        return moved

    def setsecondformfieldN(self,choice,window=None):
        if self._refuse_unset_field(self.nominalps,choice):
            return
        old=self._old_second_form_field(self.nominalps)
        left=self._note_data_left_in_old_field(self.nominalps,old,choice)
        self._offer_to_move_frames(self.nominalps,old,choice,left)
        self.secondformfield[self.nominalps]=self.pluralname=choice
        self._checknames_follow_the_field()
        if self.statusisup():
            self.program.mainwindow.status.updatefields()
        self.attrschanged.append('secondformfield')
        for entry in self.program.db.entries:
            entry.plvalue(self.pluralname) # get the right field!
        # OCCASION 2: the name changed, so every sense's `pl` must be
        # re-pointed — and the OLD key dropped, or senses go on resolving
        # to the field the user just abandoned. The loop above only indexes
        # the Field object under the entry; it does not touch `ftypes`.
        self.register_second_forms()
        self.refreshattributechanges()
        if window:
            window.destroy()
    def setsecondformfieldV(self,choice,window=None):
        if self._refuse_unset_field(self.verbalps,choice):
            return
        old=self._old_second_form_field(self.verbalps)
        left=self._note_data_left_in_old_field(self.verbalps,old,choice)
        self._offer_to_move_frames(self.verbalps,old,choice,left)
        self.secondformfield[self.verbalps]=self.imperativename=choice
        self._checknames_follow_the_field()
        if self.statusisup():
            self.program.mainwindow.status.updatefields()
        self.attrschanged.append('secondformfield')
        for entry in self.program.db.entries:
            """Doesn't do anything??!?"""
            entry.fieldvalue(self.imperativename,self.program.params.analang) # get the right field!
        # OCCASION 2, verbal half — see `setsecondformfieldN`. And this is
        # part of the answer to the "Doesn't do anything??!?" above: the
        # loop indexes the Field under the entry and stops there. Pointing
        # `imp` at it is what makes the forms readable by code.
        self.register_second_forms()
        self.refreshattributechanges()
        if window:
            window.destroy()
    def setprofile(self,choice=None,window=None,**kwargs):
        # **kwargs mirrors setcheck below, and for the same reason: the caller
        # says WHICH next one it wants (toverify=True, wsorted=True …) and only
        # nextprofile can act on that. Without it, setprofile(toverify=True)
        # raised TypeError — the interface every call site was already written
        # against (sorting_engine.nprofile), and nextprofile has taken **kwargs
        # all along. Crashed a field machine out of the mainloop, since it fires
        # from drive_work's on_done where nothing catches it.
        if not choice:
            choice=self.program.status.nextprofile(**kwargs)
        self.program.slices.profile(choice)
        self.program.mainwindow.status.updateprofile()
        if self.program.params.cvt() != 'T': #profiles don't determine tone checks
            #in case checks changed:
            firstcheck=self.program.status.updatechecksbycvt()[0]
            if self.program.params.check() != firstcheck:
                self.program.params.check(firstcheck)
                self.attrschanged.append('check')
        self.attrschanged.append('profile')
        self.refreshattributechanges()
        self.program.mainwindow.status.sync_active_cell()
        if window:
            window.destroy()
    def setcvt(self,choice,window=None):
        task_base=self.program.task_base()
        # REFUSE A TIER THIS TASK FAMILY HAS NO TASK FOR, BEFORE SETTING IT.
        # Setting it first left a Transcribe task running on CV/VC/σ, which
        # the letter pages cannot handle (KeyError in the alphabet's per-tier
        # tables), and "go back" then built a task from None (pre-workshop
        # audit, 2026-10-12).
        task=getattr(self.program,'task',None)
        if task is not None and getattr(task,'cvt_sensitive',False):
            from tasks.tasks import task_for_tier
            if task_for_tier(task_base,choice) is None:
                log.info(_("No {task_base} task for {cvt}; not changing the "
                           "tier.").format(task_base=task_base,cvt=choice))
                if window:
                    window.destroy()
                return
        self.program.params.cvt(choice)
        self.attrschanged.append('cvt')
        if self.statusisup():
            self.program.mainwindow.status.updatecvt()
        self.refreshattributechanges()
        if not self.program.task:
            log.info(_("No task, apparently, so not worried about changing cvt"))
        elif self.program.task.cvt_sensitive: #Sort and Transcribe
            # ONE TABLE, NOT `task_base+choice`: the concatenation made
            # "SortS" (the segmental base) out of choosing S on a vowel
            # sort, and "SortSyllableV" out of choosing V on the syllable
            # sort. See tasks.task_for_tier (2026-10-02).
            from tasks.tasks import task_for_tier
            newtaskclass=task_for_tier(task_base,choice)
            if newtaskclass is None:
                # CV/VC on a transcribe task: there is no such task, and
                # never was (this raised AttributeError before). The tier
                # is set; the board redraws; nothing else happens.
                log.info(_("No {task_base} task for {cvt}; staying put."
                           ).format(task_base=task_base,cvt=choice))
                self.program.mainwindow.status.maybeboard()
            else:
                log.info(_("Switching {task_base} tasks").format(task_base=task_base))
                self.program.status.makecheckok() #this is intentionally broad: *any* check
                self.program.taskchooser.maketask(newtaskclass)
        # elif isinstance(self.program.task,Sort):
        #     # log.info("Switching Sort tasks")
        #     newtaskclass=getattr(sys.modules[__name__],'Sort'+choice)
        #     self.program.status.makecheckok() #this is intentionally broad: *any* check
        #     self.program.taskchooser.maketask(newtaskclass)
        else:
            log.info(_("Not Sorting or Transcribing; chilling with cvt change."))
            self.program.mainwindow.status.maybeboard()
        if window:
            window.destroy()
    # `window=None` ON EVERY SETTER THAT A LINE CAN NOW SET IN PLACE. These
    # were written when each value was chosen in its own window, so each one
    # closed that window as its last act — and calling them with one argument
    # raised TypeError inside `on_commit`, which `ClickToEdit.commit` catches
    # and logs. So the value changed on screen and nothing was saved: the
    # second gloss language went on reading "just use Kent's English" because
    # `setglosslang2` had never run (Kent, 2026-09-15). A caught exception is
    # exactly as invisible as a dropped option.
    def setanalang(self,choice,window=None):
        """This is only used when more than one analang exists in the database"""
        log.info(_("Setting Analysis Language to {lang}").format(lang=choice))
        self.program.params.analang(choice)
        self.program.mainwindow.status.updateanalang()
        self.attrschanged.append('analang')
        self.refreshattributechanges()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
        self.program.restart()
    def setgroup(self,choice,window=None):
        # `window=None` FOR THE SAME REASON AS THE LANGUAGE SETTERS BELOW:
        # the group is now set in place by a click-to-edit field, which
        # calls its setter with one argument. Without the default that is a
        # TypeError inside `on_commit`, which `ClickToEdit.commit` catches
        # and logs — so the value would change on screen and nothing would
        # be saved (2026-09-30).
        log.debug(_("setting group: {group}").format(group=choice))
        self.program.status.group(choice)
        if self.program.params.cvt() == 'T':
            self.program.mainwindow.status.updatetonegroup()
        else:
            self.program.mainwindow.status.updatecvgroup()
        if isinstance(self.program.task,Sort) and (
                hasattr(self.program.task,'menu') and
                        self.program.task.menu):
            self.program.task.menubar.redoadvanced()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
        log.debug(_("group {group} set: {val}").format(group=choice, val=self.program.status.group()))
    def setgroup_comparison(self,choice,window):
        """This doesn't show up on the status window"""
        if hasattr(self,'group_comparison'):
            log.debug(_("group_comparison: {val}").format(val=self.group_comparison))
        self.set('group_comparison',choice,window,refresh=False)
        #getattr: same reason as the guarded read above — a log line must never be
        #able to raise (see tasks.transcribe_glyph.setgroup_comparison).
        log.debug(_("group_comparison: {val}").format(
                        val=getattr(self,'group_comparison',None)))
    def _tone_frame_sets_the_form(self,frame):
        """Choosing a tone frame built on another form switches to that form.

        A FRAME IS BOUND TO ONE FORM, and its words are sliced, read and
        verified under it (Kent, 2026-10-12: a plural frame's words grouped
        by their citation profile "should not be"; verification stored "by
        actual ftype, i.e., from the T.location being verified"). Every
        frame of the ps is offered, and picking one on a different form is
        "an instance where a user choice moving the ftype makes sense".

        So: set the form, rebuild the slices from that form's profiles
        (the full rebuild — `db.load_ps_profiles` alone leaves the session's
        slices stale), keep the ps, and let the ftype branch of
        `refreshattributechanges` settle the check, the group and the page.
        The profile becomes the new form's first one if the old one is not
        among them. Returns True if the form changed.

        Never raises: a failed rebuild is logged, and the form still
        follows the frame, so nothing is read or written under the wrong
        one."""
        ps=self.program.slices.ps()
        form=self.program.params.frame_form(ps,frame)
        if not form or form == self.program.params.ftype():
            return False
        log.info("tone frame %r is built on the %r form; switching to it from "
                 "%r", frame, form, self.program.params.ftype())
        self.program.params.ftype(form)
        try:
            self.program.profiles.rebuild_slices(form)
            self.program.slices.ps(ps) #keeps the ps; makes the profile ok for it
        except Exception as e:
            log.info("could not rebuild the slices for the %r form (%r)",
                     form, e)
        if self.statusisup():
            for update in ('updatewordcheck','updateprofile'):
                try:
                    getattr(self.program.mainwindow.status,update)()
                except Exception:
                    pass
        self.attrschanged.append('ftype')
        return True
    def setcheck(self,choice=None,window=None,**kwargs):
        if not choice:
            choice=self.program.status.nextcheck(**kwargs)
        self.program.params.check(choice)
        if self.program.params.cvt() == 'T':
            # `self._tone_frame_sets_the_form(choice)` is WITHHELD until it
            # is verified with a plural-rich database: it rebuilds the
            # session's slices from the frame's form, which nothing has
            # profiled yet, and nothing rebuilds them back for the next
            # task (pre-workshop audit, 2026-10-12).
            self.program.mainwindow.status.updatetoneframe()
        else:
            self.program.mainwindow.status.updatecvcheck()
        # NO ftype WRITE HERE. Plan 6 briefly set the ftype from the check on
        # cvt 'S'; reverted 2026-09-30. The form is slice-scope — it belongs
        # beside the profile class, not in the check slot — so it is chosen
        # on the slice line and the CHECK follows it, not the reverse.
        # `makecheckok` is what realigns the check when the form changes,
        # and `refreshattributechanges`' ftype branch is what calls it.
        self.attrschanged.append('check')
        self.refreshattributechanges()
        if window:
            window.destroy()
    def setwordcheck(self,choice=None,window=None):
        """Pick WHICH FORM of the word a whole-word task works on.

        A WORD CHECK, NOT A CVT CHECK (Kent, 2026-09-29: "these are **word**
        checks, not cvt checks"). `setcheck` above picks segments WITHIN a
        form; this picks the form. They are independent, so this does not go
        near `params.check()` or `updatechecksbycvt` — see §9 of
        the second-form flags audit.

        NOT A GATE. An unavailable choice — a `pl` whose field was cleared
        while the page was open — falls back to `lc` and says so, because
        `lc` always exists and a collection page with no form to collect is
        worse than one collecting the wrong one.

        ONE PLACE TO WRITE. `params.ftype()` is the only home for the word
        form as of 2026-09-29 — no task keeps a copy, so nothing else has to
        be kept in step. This used to set `task.ftype` as well, because the
        task's copy and the global drifted and `categories.py` raised an
        ErrorNotice when they did.
        """
        choice=self.program.params.resolve_word_check(choice)
        self.program.params.ftype(choice)
        if self.statusisup():
            self.program.mainwindow.status.updatewordcheck()
        self.attrschanged.append('ftype')
        self.refreshattributechanges()
        if window:
            window.destroy()
    def setbuttoncolumns(self,choice,window=None):
        self.buttoncolumns=choice
        if self.statusisup():
            self.program.mainwindow.status.updatebuttoncolumns()
        # AND TELL THE PAGE. This stored the value, relabelled the line, and
        # stopped — no `attrschanged`, no `refreshattributechanges`, so unlike
        # `ftype` or the gloss languages there was no path from this setting to
        # anything on screen. `SortButtonFrame.__init__` takes a SNAPSHOT
        # (`self.buttoncolumns=self.task.buttoncolumns`), so a frame is right
        # for whatever the setting was when it was built and can never change
        # afterwards.
        #   That is the whole of the two-month-old "the buttoncolumns setting
        # doesn't work" report: it worked, on the NEXT open, which from the
        # user's chair is indistinguishable from not working. Kent, 2026-09-30:
        # "buttoncolumns doesn't apply until you leave the task and return, so
        # this was not obvious to test" — and, on where the buttons are,
        # "both on Sort!, not before, since the settings is meaningless
        # before", which is why 0 frames is a normal answer here and not a
        # failure.
        #   AND THE WINDOW'S COPY FIRST, which is the one that actually
        # decides. `TaskDressing.inherittaskattrs` (ui_shell.py:3227) copies
        # `buttoncolumns` off `program.settings` onto the task window — "Make
        # these directly available" — and that copy is taken when the TASK
        # WINDOW is built. `SortButtonFrame` reads `self.task.buttoncolumns`,
        # which resolves through the task→window bridge to that copy, not to
        # the setting; so does `Sort`'s own `self.buttoncolumns`
        # (sorting_engine.py:208, :2028).
        #   That is the whole of "it needs a task restart". The run window and
        # its button frame are rebuilt constantly — Kent's log of 2026-10-01
        # shows run window 163 destroyed and rebuilt, then 272, then 375 —
        # and every rebuild re-read the STALE WINDOW COPY. Only building a new
        # task window refreshes it.
        #   Two sources of truth for one setting, with nothing keeping them in
        # step. Fixed here at the setter rather than by deleting the copy,
        # because `glosslangs` is copied in the same loop and the readers have
        # not been audited; see the duplicated-settings item.
        for holder in (getattr(getattr(self.program,'task',None),'ui',None),
                       getattr(self.program,'mainwindow',None)):
            if holder is not None and hasattr(holder,'buttoncolumns'):
                try:
                    holder.buttoncolumns=choice
                except Exception as e:
                    log.info("could not update the window's buttoncolumns "
                             "copy on %r: %r",holder,e)
        # Then the frames already on screen, which hold their own snapshot
        # taken at BUILD time and would otherwise wait for the next rebuild.
        try:
            n=self.program.sort_ui.relayout_group_buttons(choice)
            log.info("button columns set to %r; re-laid %d sort button "
                     "frame(s)",choice,n)
        except Exception as e:
            log.info("could not re-lay the sort buttons for %r columns: %r",
                     choice,e)
        if window:
            window.destroy()
    def setmaxslice(self,choice,window=None):
        # Words shown per page in the syllable-prep verify list (SyllableSliceDict
        # reads settings.get('syllable_max_slice')). Field-tunable per machine:
        # smaller = faster pages but more of them, larger = fewer pages. set()
        # auto-saves to the 'ui' domain.
        try:
            self.syllable_max_slice=int(choice) # attribute, like buttoncolumns;
                # persisted via DOMAIN_MAPPING['ui'] + the settings save mechanism
        except (TypeError,ValueError):
            return # leave the chooser open on bad input so the user can retry
        # Close the chooser FIRST, then re-slice/redraw on the next event-loop
        # pass, so the dialog disappears immediately instead of lingering through
        # the (slightly slow) re-slice and only dying afterward. after() lets the
        # window teardown render before the work runs, and avoids a synchronous
        # Tk flush (fragile under XWayland on this box).
        if window:
            window.destroy()
        if not self.statusisup():
            return
        status=self.program.mainwindow.status
        status.updatemaxslice() # the "Showing N words per page" label
        # Re-slice to the new cap so the prep board shows the new pages
        # (1@150 → 1-3@50) now, not only after the next prep run. maybeboard()
        # rebuilds the prep board via _prep_board_data, whose build() re-slices
        # the checks whose cap changed and re-derives 'done' from the durable
        # per-sense codes (so verified words stay verified). Syllable prep only.
        if self.program.params.cvt()=='σ':
            status.after(10,status.maybeboard)
    # `window=None` on all three (2026-09-30): these lines are click-to-edit
    # now, and a click-to-edit setter is called with ONE argument. Without
    # the default that is a TypeError inside `on_commit`, which
    # `ClickToEdit.commit` catches and logs — so the value would change on
    # screen and nothing would be saved. Same trap as the language setters.
    def setmaxprofiles(self,choice,window=None):
        self.maxprofiles=choice
        self.program.mainwindow.status.updatemaxprofiles()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setmaxpss(self,choice,window=None):
        self.maxpss=choice
        self.program.mainwindow.status.updatemaxpss()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setmulticheckscope(self,choice,window=None):
        self.cvtstodo=self.program.task.cvtstodo=choice
        self.program.mainwindow.status.updatemulticheckscope()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setglosslang(self,choice,window=None):    # see setanalang
        self.glosslangs.lang1(choice)
        self.program.mainwindow.status.updateglosslangs()
        self.attrschanged.append('glosslangs')
        self.refreshattributechanges()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setglosslang2(self,choice,window=None):   # see setanalang
        if choice:
            self.glosslangs.lang2(choice)
        elif len(self.glosslangs)>1:
            self.glosslangs.pop(1) #if lang2 is None
        self.program.mainwindow.status.updateglosslangs()
        self.attrschanged.append('glosslangs')
        self.refreshattributechanges()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setparserasklevel(self,choice,window=None):   # see setanalang
        self.program.taskchooser.parser.asklevel(choice)
        self.program.mainwindow.status.updateparserasklevel()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setparserautolevel(self,choice,window=None):  # see setanalang
        self.program.taskchooser.parser.autolevel(choice)
        self.program.mainwindow.status.updateparserautolevel()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setsortpooled(self,choice,window=None):
        """'pooled' (groups of profiles) or 'single' (one profile at a time)."""
        self.sortpooled=(choice=='pooled')
        self.storesettingsfile()
        self.program.status_dirty=True #the to-sort lists change with the mode
        status=self.program.mainwindow.status
        status.updatesortpooled()
        status.maybeboard() #the highlight shows what "Sort!" will sort
        if window:
            window.destroy()
    ALL_PS='<all ps>' # the ps chooser's "All": every ps sorts together (segments)
    def setps(self,choice,window=None):               # see setanalang
        # "All" keeps the current ps as the page's own and pools across every ps
        # (program.sorting_all_ps; Kent 2026-11-25); any real ps turns that off.
        self.sortallps=(choice==self.ALL_PS)
        self.storesettingsfile()
        if self.sortallps:
            self.program.mainwindow.status.updateps()
            self.program.mainwindow.status.maybeboard()
            if window:
                window.destroy()
            return
        self.program.slices.ps(choice)
        self.program.mainwindow.status.updateps()
        self.attrschanged.append('ps')
        self.refreshattributechanges()
        self.program.mainwindow.status.maybeboard()
        if window:      # None when the value was set in place, not in a dialog
            window.destroy()
    def setexamplespergrouptorecord(self,choice,window):
        self.set('examplespergrouptorecord',choice,window)

if __name__ == '__main__':
    # global _
    # try: #translation
    #     _
    # except NameError:
    #     def _(x):
    #         return x
    # from dummy import App,TaskChooser
    from main import App,TaskChooser
    program=App({'version':'0.0b',
                'name':'test',
                'hostname':'test',
                'testing':False,
                'exceptiononload':False,
                'theme':'Kim'})
    program.taskchooser=TaskChooser()
    program.taskchooser.filename="test.lift"
    program.testing=True
    from settings import Settings
    Settings(program)
