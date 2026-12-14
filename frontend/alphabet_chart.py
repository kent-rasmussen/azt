#!/usr/bin/env python3
# coding=UTF-8
"""This module controls manipulation of alphabet charts from LIFt databases"""
import os, sys
from utilities.i18n import _
from utilities import logsetup
log=logsetup.getlog(__name__)
logsetup.setlevel('INFO',log) #for this file
from utilities import file
from io_put import lift, alphabet_chart_pdf
from frontend import ui
# import pyautogui

class DraggableLabel(ui.Label):
    def __init__(self, parent, *args, **kwargs):
        kwargs['draggable']=True #this provides dnd methods
        super().__init__(parent, *args, **kwargs)
class DroppableLabel(ui.Label):
    """This contains exactly one method which has to be customized.
    Super calls this from ui.Label (as part of its dnd_commit), so this
    can't be brought into the larger class with just a kwarg"""
    def dnd_commit(self, target, event):
        if target:
            # print(f"Dropped to index {self.index}")
            target.dragged_to.set(self.index)
    def __init__(self, parent, *args, **kwargs):
        kwargs['droppable']=True #this provides dnd_accept
        super().__init__(parent, *args, **kwargs)
class OrderAlphabetUI(ui.Window):
    """UI-only class for ordering glyphs and selecting picturable words.
    Requires data attributes (order, exids, exobjs, etc.) to be set by a
    data mixin (AlphabetChartData) before __init__ is called."""
    # def print_chart_screenshot(self):
    #     log.info("Calling print_chart")
    #     region=(
    #         self.frame.winfo_x()+self.winfo_x(),
    #         self.frame.winfo_y()+self.winfo_y(),
    #         self.frame.winfo_width(),
    #         self.frame.winfo_height()
    #     )
    #     self.screenshot=pyautogui.screenshot(region=region)
    #     filename=f"AlpabetChart[{self.db.analang}]x{self.ncolumns}.pdf"
    #     self.screenshot.save(file.getdiredurl(self.db.reportdir,filename))
    def select_example(self,glyph):
        """Pick a word to illustrate `glyph`, with the chart hidden meanwhile.

        THE REVEAL IS IN A `finally`, and was not. `self.deiconify()` was the
        LAST STATEMENT of this method, so anything that raised between the
        withdraw and it left the user looking at nothing: the picker had
        raised out of its own constructor (`Image.compile` on a PosixPath)
        and the chart stayed hidden behind it. Kent, webview, 2026-09-14:
        "NWAA: close image selection window, to nothing". The 420x260 window
        in that log is the picker, fitted to the content it never got.

        A window hidden for a child, revealed on the happy path only, is the
        most-repeated bug shape in this app (the work-outliving-its-window
        item, and the run-window reveals before it). The body moved
        into `_select_example` so the guarantee is structural rather than a
        rule someone has to remember while editing.
        """
        self.withdraw()
        try:
            self._select_example(glyph)
        finally:
            try:
                self.chart.reflow()  # sync: grow canvas/scrollregion to new content
            except Exception as e:
                log.info("chart reflow after the picker failed: %r",e)
            self.deiconify()
            self.update_idletasks()
    def _select_example(self,glyph):
        w=SelectFromPicturableWords(self,self.db,glyph)
        w.wait_window(w)
        if hasattr(w,'selected'):
            self.exids[glyph]=w.selected #.id
            # The picker's own object first — db.sensedict returns a different
            # sense for the same id, with no illustrationvalue (see select()).
            self.exobjs[glyph]=(getattr(w,'selected_sense',None)
                                or self.db.sensedict[w.selected])
            self.save_settings()
            kw=self.get_kwargs(glyph)
            if 'image' not in kw:
                # get_kwargs omits 'image' when there's no compiled bitmap;
                # this is an UPDATE of an existing button, so the previous
                # pick's picture would otherwise stay under the new word.
                self.buttons[glyph].b['image']=''
            for k,v in kw.items():
                self.buttons[glyph].b[k]=v
            # DIAG-chartimg (2026-07-31, grep to remove): the picture shows on
            # the picker page and not here, with no error anywhere — so the
            # bitmap is good and the button DID get an image. That leaves a
            # silent Tk failure: the PhotoImage garbage-collected, or made in a
            # different interpreter than this widget (there is a second
            # "fakeroot" for image scaling). Print the identity of both sides.
            try:
                img=getattr(self.exobjs[glyph],'image',None)
                ph=getattr(img,'scaled',None)
                b=self.buttons[glyph].b
                log.info("DIAG-chartimg %s: sense=%s img=%s photo=%s "
                         "size=%sx%s widget_image=%r compound=%r "
                         "tk_photo=%s tk_widget=%s",
                         glyph, id(self.exobjs[glyph]), id(img) if img else None,
                         ph, getattr(ph,'width',lambda:'?')(),
                         getattr(ph,'height',lambda:'?')(),
                         b['image'], b['compound'],
                         getattr(ph,'tk',None), getattr(b,'tk',None))
            except Exception as e:
                log.info("DIAG-chartimg failed for %s: %s",glyph,e)
        # No reveal here: `select_example`'s `finally` reflows and deiconifies
        # however this returns.
    def get_kwargs(self,g):
        if self.exobjs[g] is not None:
            # `.scaled` is a LAZY CACHE, not something an Image always has:
            # scale()/compile() populate it, and Image(compile_now=False) skips
            # it entirely. A perfectly good picture can therefore have base_img
            # and no `scaled`, and reading it straight raised AttributeError.
            # SCALE IT rather than dropping the picture — the user picked that
            # word to see it. Same call the picker uses (set_up_images).
            kw={'text':self.exobjs[g].entry.lcvalue()}
            img=getattr(self.exobjs[g],'image',None)
            if img is None:
                # LOAD IT. `.image` is only ever attached by
                # getimagelocationURI, which runs over the PICKER's sense list —
                # so an example that came from a saved exid, or from a different
                # object out of db.sensedict, arrives here with no image at all
                # and used to fall straight through to "no usable image" with no
                # attempt and no error (Kent 2026-07-31: the picture shows on the
                # picker page and not on the chart).
                if getimagelocationURI(self.exobjs[g]):
                    log.info("chart: ‘%s’ — couldn’t attach an image to the "
                             "chosen word.",g)
                img=getattr(self.exobjs[g],'image',None)
            scaled=getattr(img,'scaled',None) if img is not None else None
            if scaled is None and img is not None:
                try:
                    scaled=img.scale(1,pixels=100,scaleto='height')
                except Exception as e:
                    log.info("chart: couldn’t scale the image for ‘%s’ (%s)",g,e)
                    scaled=None
            if scaled is not None:
                kw['image']=scaled
            else:
                log.info("chart: ‘%s’ has an example with no usable image; "
                         "showing the word without a picture.",g)
            return kw
        elif self.exids[g]:
            # A CHOSEN word with no displayable picture. Since 2026-07-30 a saved
            # pick whose image won't load KEEPS its id instead of being silently
            # deleted, so this branch is now REACHABLE — and it used to fall off the
            # end returning None, which the caller unpacks with .items(). Show the
            # word without a picture: the user's choice is visible, and the log line
            # from init_chart_data says why there's no image.
            sense=self.db.sensedict.get(self.exids[g])
            try:
                return {'text':sense.entry.lcvalue() if sense is not None else "?"}
            except Exception as e:
                log.info("chart: no text for chosen ‘%s’ (%s)",g,e)
                return {'text':"?"}
        else:
            return {'text':"?"}
    def column_config(self,change,event=None):
        self.ncolumns+=change
        # log.info(f"Setting {self.ncolumns} columns")
        if self.ncolumns == max(list(self.ncolopts)):
            # log.info(f"Maxed out at {self.ncolumns} columns")
            # self.config_buttons["col+"].grid_remove()
            self.config_buttons["col+"]['state'] = 'disabled'
        else:
            # self.config_buttons["col+"].grid()
            self.config_buttons["col+"]['state'] = 'normal'
        if self.ncolumns == min(self.ncolopts):
            # log.info(f"Minned out at {self.ncolumns} columns")
            self.config_buttons["col-"]['state'] = 'disabled'
            # self.config_buttons["col-"].grid_remove()
        else:
            # self.config_buttons["col-"].grid()
            self.config_buttons["col-"]['state'] = 'normal'
        self.reflow_chart()
    def reflow_chart(self):
        self.save_settings()
        if set(self.buttons).issuperset(self.show_order):
            for n,g in enumerate(self.show_order):
                self.buttons[g].grid(row=n//self.ncolumns,
                                    column=n%self.ncolumns)
            for g in self.buttons.keys()-set(self.show_order):
                self.buttons[g].grid_forget()
            self.chart.reflow()  # sync: grow canvas/scrollregion to new content
        else:
            self.show_chart() #If buttons are missing, restart.
            return
    def alphabet_config(self):
        """This is only run once, on init"""
        self.config_columns=25
        self.config_config=ui.Frame(self.outsideframe,c=2,r=0,sticky='nw')
        self.config_buttons={}
        for text, command in [(_("(un)hide"),self.hide_letters),
                            (_("reorder"),self.reorder_alphabet),
                            (_("re-alphabetize"),self.alphabetize_order)
                        ]:
            self.config_buttons[text]=ui.Button(self.config_config,
                                            text=text,
                                            command=command,
                                            r=self.config_config.grid_size()[1])
        self.reorder_alphabet()
    def grid_by_n(self,n):
        return n//self.config_columns, n%self.config_columns
    def make_glyph_label(self,glyph):
        """This is needed because I need to pass a variable with a trace calling
        a method here"""
        l=ui.Label(self.dropframes[self.order.index(glyph)],
                    text=glyph,
                    draggable=True,c=1)
        l.dragged_to=ui.IntVar(name=glyph)
        if not hasattr(self,'_dragvars'):
            self._dragvars={}
        self._dragvars[glyph]=l.dragged_to # read in update_order (any backend)
        l.dragged_to.trace_add('write', self.update_order)
        return l
    def make_frame_and_droppable(self):
        """These are only done once, on setup"""
        n=len(self.config_order.winfo_children())
        r,c=self.grid_by_n(n)
        f=ui.Frame(self.config_order, r=r, c=c, sticky='news')
        self.dropframes.append(f)
        l=DroppableLabel(self.dropframes[n], text=' ', sticky='news')
        l.index=n
        self.droppables.append(l)
        return f,l
    def reorder_alphabet(self):
        try:
            self.config_buttons[_('reorder')].grid_remove()
            self.config_buttons[_("(un)hide")].grid()
            self.config_buttons[_("re-alphabetize")].grid()
            self.config_hiding.destroy()
        except Exception:
            pass
        self.config_order=ui.Frame(self.outsideframe,c=1,r=0)
        self.droppables=[]
        self.draggables=[]
        self.dropframes=[]
        for i in self.order:
            self.make_frame_and_droppable()
            self.draggables.append(self.make_glyph_label(i))
        self.make_frame_and_droppable() #one more, for the end
    def update_order(self,glyph,index,mode):
        """Figure out what to do with glyphs pushed to the end"""
        # The variable itself, not root.getvar(name): webview's Root has no Tcl
        # variable table (AttributeError on a drop, Kent 2026-12-03). The trace
        # passes the variable's name, which is the glyph.
        index_dest=int(self._dragvars[glyph].get())-1 #be inclusive
        index_orig=self.order.index(glyph)
        # pull from the max first, put to the min first.
        if index_orig>index_dest: #moving down/left
            to_move=self.order[index_orig:index_dest:-1]
        else: #moving right, don't move the dropped-to indexed glyph
            to_move=self.order[index_dest:index_orig-1:-1]
        # log.info(f"Moving from index {index_orig} to {index_dest} "
        #         "({len(to_move)} total)")
        indexes_to_move=[self.order.index(i) for i in to_move]
        storage={self.order[i]:self.draggables.pop(i) for i in indexes_to_move}
        # log.info(f"Going to move {to_move} ({index_dest}-{index_orig})")
        # log.info(f"{len(storage)} stored labels: {storage.keys()}")
        self.order.remove(glyph)
        if index_orig>index_dest: #moving down/left
            self.order.insert(index_dest+1,glyph)
        else:
            self.order.insert(index_dest,glyph)# .remove() shifts -1
        for i in indexes_to_move[::-1]: #lowest index first this time
            to_replace=to_move[indexes_to_move.index(i)]
            # log.info(f"replacing {to_replace} with {self.order[i]} @{i}")
            storage[to_replace].grid_remove() #one at a time
            self.draggables.insert(i,self.make_glyph_label(self.order[i]))
            self.update_idletasks()
        index3=self.order.index(glyph)
        text=(f"Glyph '{glyph}' moved to index {index_dest} (between "
                f"{self.order[index3-1]} and ")
        if len(self.order) > index3+1:
            text+=f"{self.order[index3+1]})"
        else:
            text+="the end)"
        log.info(text)
        self.update_shown() #since the order changed
    def alphabetize_order(self):
        """This does unicode code points, which isn't likely what you want. But
        this should help users move closer to what they want, where they only
        have to shuffle the non-ASCII characters."""
        self.order.sort()
        self.reorder_alphabet()
        self.update_shown() #since the order changed
    def hide_letters(self):
        log.info("Going to hide_letters")
        try:
            self.config_buttons[_('reorder')].grid()
            self.config_buttons[_("(un)hide")].grid_remove()
            self.config_buttons[_("re-alphabetize")].grid_remove()
            self.config_order.destroy()
        except Exception:
            pass
        self.config_hiding=ui.Frame(self.outsideframe,c=1,r=0)
        for i in self.order:
            n=len(self.config_hiding.winfo_children())
            self.show_bits[i]=ui.CheckButton(self.config_hiding, text=i,
                                        variable=self.hide_vars[i],
                                        sticky='news',
                                        r=n//self.config_columns,
                                        c=n%self.config_columns,
                                        selectimage=None,
                                        ipadx=0,
                                        ipady=0
                                    )
    def update_shown(self,*args):
        self.show_order=[i for i in self.order
                        if not self.hide_vars[i].get()
                        if not self.show_pictured_only or (
                                            i in self.exids and self.exids[i])
                    ]
        self.reflow_chart()
    def _show_all(self):
        self.show_pictured_only=False
        self.config_buttons[_("Pictured Only")].grid()
        self.config_buttons[_("Show All")].grid_remove()
        self.update_shown()
        # print(f"Showing this alphabetical order: {self.show_order}")
    def _show_pictured_only(self):
        selected_already=[i for i in self.exids if self.exids[i]]
        if len(selected_already) >= self.show_at_least:
            self.show_pictured_only=True
            self.update_shown()
            self.config_buttons[_("Pictured Only")].grid_remove()
            self.config_buttons[_("Show All")].grid()
        else:
            self._show_all()
        # print(f"Showing this alphabetical order: {self.show_order}")
    def show_chart(self):
        """This is run any time new buttons are needed, not just on init
        self.chart init is in chart_config"""
        try:
            for i in self.chart.content.winfo_children():
                i.destroy()
        except Exception:
            pass
        for n,g in enumerate(self.show_order):
            self.buttons[g]=ui.Frame(self.chart.content,
                                    r=n//self.ncolumns,
                                    c=n%self.ncolumns,
                                    sticky='news',
                                    )
            self.buttons[g].l=ui.Label(self.buttons[g], #letter(s)
                                        text=g,font='title',
                                        r=0,c=0)
            self.buttons[g].b=ui.Button(self.buttons[g], #picture and word
                                        choice=g,
                                        compound='top', #picture placement
                                        command=self.select_example,
                                        sticky='news',
                                        r=1,c=0,
                                        **self.get_kwargs(g))
        self.chart.reflow()  # sync: grow canvas/scrollregion to new content
    def chart_config(self):
        self.chart=ui.ScrollingFrame(self.frame,r=2,c=1,ipadx=20,ipady=20)
        self.configFrame=ui.Frame(self.outsideframe, r=1, c=2, sticky='n')
        column_config=ui.Frame(self.configFrame,
                                r=self.configFrame.grid_size()[1])
        self.config_buttons['coll']=ui.Label(column_config,
                                        text=_("Columns"),c=1)
        for text,choice in [('+',1),('-',-1)]:
            self.config_buttons['col'+text]=ui.Button(column_config,
                                        text=text, choice=choice,
                                        command=self.column_config,
                                        ipadx=5,
                                        c=1+choice)
        for text,command in [
                (_("All on One Page"), lambda x=True:self.print_chart(one_page=x)),
                (_("Pictured Only"), self._show_pictured_only),
                (_("Show All"), self._show_all),
                (_("Charis"), self.toggle_font),
                (_("PDF"), self.print_chart)]:
            self.config_buttons[text]=ui.Button(self.configFrame,
                                        text=text, command=command,
                                        r=self.configFrame.grid_size()[1], c=0)
    def toggle_font(self):
        fonts = ["Charis", "Andika"]
        current_font = self.config_buttons.get(_("Charis"), self.config_buttons.get(_("Andika")))
        
        # Find current index
        current_text = current_name = current_font.cget('text')
        
        try:
            next_index = (fonts.index(current_name) + 1) % len(fonts)
        except ValueError:
            next_index = 0
            
        new_text = next_font = fonts[next_index]
        
        # Remove old key
        self.config_buttons.pop(current_text, None)
        # Update text
        current_font.configure(text=new_text)
        # Add new key
        self.config_buttons[new_text] = current_font
        
        self.chart_font = next_font
        log.info(f"Switched font to {self.chart_font}")
    def print_chart(self,one_page=False):
        log.info("Calling print_chart")
        items = []
        for g in self.show_order:
             sense = self.exobjs.get(g)
             if sense is not None:
                 word = sense.entry.lcvalue()
                 # Get absolute path to image
                 image_path = None
                 uri = sense.illustrationURI(local_only=True) #images are data
                 if uri and file.exists(uri):
                     image_path = uri
                 
                 items.append((g, word, image_path))
             else:
                 items.append((g, "", None))
        
        title = self.chart_title.get()
        font_name = getattr(self, 'chart_font', "Charis")
        code=f'[{self.db.analang}]'    
        title_bits=title.split(' ')
        if code not in title:
            title_bits.append(code) 
        title_bits.extend([f'x{self.ncolumns}', font_name])
        filename='_'.join(title_bits)+'.pdf'
        filepath = file.getdiredurl(self.db.reportdir,filename)
        
        made_with = f"Made with {self.program.name} ({self.program.url})"
        
        made=alphabet_chart_pdf.create_chart(filepath, items, title,
                        self.ncolumns, self.pagesize, font_name,
                        one_page=one_page,
                        copyright_text=self.chart_copyright.get(),
                        made_with=made_with,
                        analang=self.db.analang)
        #create_chart returns the column count it ACTUALLY used (one_page can
        #shrink it), or the string "using_helvetica", or None if it bailed. Only a
        #real count may become self.ncolumns: anything else makes every later
        #redraw die on n//self.ncolumns (and gets persisted to alphabet_ncolumns).
        if isinstance(made,int) and made > 0:
            self.ncolumns=made
        elif made not in (None,"using_helvetica"):
            log.warning("create_chart returned %r, which is not a column count; "
                        "keeping %s columns.",made,self.ncolumns)

        from utilities.utilities import show_finished_pdf
        show_finished_pdf(filepath)

        if made == "using_helvetica":
            q=ui.Window(self,title=_("Helvetica warning"))
            ui.Label(q.frame,text=_("This PDF uses Helvetica because neither Charis nor Andika were found; "
            "install one of them for better glyph treatment."),sticky='news')
            # ui.Button(q.frame,text=_("OK"),cmd=q.destroy,r=1,sticky='news')
            q.lift()
            return
        self.reflow_chart() #don't do this if self.columns is messed with
        q=ui.Window(self,title=_("Is this a final PDF?"))
        q_text=_("Are you done with this PDF?")
        q_button_text=_("Yes, it’s perfect")
        q_text+='\n'+_("Click {yes} to store and share with your data."
                        "").format(yes=q_button_text)
        ui.Label(q.frame,text=q_text,sticky='news')
        ui.Button(q.frame,text=q_button_text,
                    cmd=lambda x=filepath:self.program.data_repo['git'].add(x,
                                                                        force=True),
                    r=1,sticky='news')
        b2_text=_("I see spelling problems; \nshow me word data")
        ui.Button(q.frame,text=b2_text,
                    cmd=self.show_sort_data,
                    r=2,sticky='news')
        q.lift()
    def show_sort_data(self):
        # Hide the syllable-prep checks (#_/_#/syls and their -slice variants)
        # from this orthography-focused view; they're sort bookkeeping, not
        # word data. Mirrors the board's _is_syl_prep filter. Legacy
        # '#C-slice'/'C#-slice' are hidden too, but NOT '#C'/'C#' themselves:
        # those are LOCATION groups now, i.e. word data (Kent 2026-12-04:
        # primitives renamed #C→#_, C#→_#).
        p=self.program.params
        def _is_syl_prep(name):
            base=str(name).rsplit('-',1)[0] if '-' in str(name) else name
            return p.is_syllable_primitive_check(name) or \
                   p.is_syllable_primitive_check(base) or \
                   str(name) in ('#C-slice','C#-slice')
        title=_("Printed chart examples")
        text=_("Printed chart with these examples:")+'\n'
        text_list=[f"{k}: {self.exobjs[k].annotations_to_update(exclude=_is_syl_prep)}"
            for k in [i for i in self.order if i in self.exids and i in self.exobjs]
            if self.exobjs[k]
        ]
        npages=(len(text_list)+9)//10
        for pg,i in enumerate(range(0,len(text_list),10),1):
            text_this=text+'\n'.join(text_list[i:i+9])
            wtitle=title if npages<=1 else f"{title} ({pg}/{npages})"
            notice=ui.Window(self,title=wtitle)
            ui.Label(notice.frame,text=text_this,sticky='news')
            log.info(text)
        
    def _hidden(self,value=dict()):
        for i in value:
            self.hide_vars[i].set(value[i])
        return {i:self.hide_vars[i].get() for i in self.hide_vars}
    def save_settings(self):
        if not hasattr(self.program, 'settings'):
            # log.info(f"settings now {self.exids=} {self.order=} {self.ncolumns=}")
            return
        log.error("If you're seeing this, you have passed a settings module, "
                "but there is no save_settings method in the parent class...")
    def edit_title(self,event=None):
        self.title_entry_field['width']=len(self.chart_title.get())+5
        self.title_entry.grid()
        self.title_entry_field.bind("<Return>",self._set_chart_title)
        self.title_label.grid_remove()
        # Focus the field immediately (same gap as edit_copyright): otherwise
        # the entry shows but takes no keyboard focus until clicked again.
        self.title_entry_field.focus_set()
        self.title_entry_field.icursor('end')
    def edit_copyright(self,event=None):
        self.copyright_entry_field['width']=len(self.chart_copyright.get())+5
        self.copyright_entry.grid()
        self.copyright_entry_field.bind("<Return>", self._set_copyright)
        self.copyright_label.grid_remove()
        # Put keyboard focus in the field immediately. Without this the entry
        # appears but never grabs focus, so the first clicks/keystrokes don't
        # land in it — typing shows nothing until OK re-reveals the label.
        self.copyright_entry_field.focus_set()
        self.copyright_entry_field.icursor('end')
    def _compose_page_title(self):
        self.chart_title.set(_("Alphabet Chart for {name}").format(name=self.analangname) +
            f" [{self.db.analang}]")
    def _set_copyright(self,event=None):
        self.copyright_label.grid()
        
        # Save copyright to global settings
        copy = self.chart_copyright.get()
        self.program.settings.mgr.set('alphabet_copyright', copy)
        # Trigger save if possible, similar to other settings logic
        if hasattr(self.program.settings, 'storesettingsfile'):
             self.program.settings.storesettingsfile(setting='alphabet')
        self.copyright_entry_field.unbind("<Return>")
        self.copyright_entry.grid_remove()
        self.save_settings()
    def _set_chart_title(self,event=None):
        self.title_label.grid()
        toset=self.chart_title.get()
        if not toset:
            self._compose_page_title()

        self.title_entry.unbind("<Return>")
        self.title_entry.grid_remove()
        self.save_settings()
    def set_up_copyright(self):
        self.chart_copyright=ui.StringVar()
        # Init Copyright from settings
        copyright_grid={'c':1,'sticky':'w'}
        import migration.converters
        if 'alphabet_copyright' in migration.converters.Converter.attrs_for_legacy_setting('alphabet'):
             default_copyright = getattr(self.program.settings, 'alpha_copyright', lambda: "DATE Set Alphabet Copyright!")() if hasattr(self.program.settings, 'alpha_copyright') else "Set Alphabet Copyright!"
             self.chart_copyright.set(self.program.settings.mgr.get('alphabet_copyright', default_copyright))
        
        self.copyrightframe=ui.Frame(self.frame, r=1, c=1, sticky='ew')
        ui.Label(self.copyrightframe, text='© ', font="small", c=0)
        self.copyright_label=ui.Label(self.copyrightframe, 
                                        textvariable=self.chart_copyright, 
                                        font="small", **copyright_grid)
        self.copyright_label.bind("<Button-1>",self.edit_copyright)
        
        self.copyright_entry=ui.Frame(self.copyrightframe, **copyright_grid)
        # ui.Label(self.copyright_entry, text=_("Copyright:"), c=1)
        self.copyright_entry_field=ui.EntryField(self.copyright_entry,
                                                textvariable=self.chart_copyright,
                                                width=len(self.chart_copyright.get()),
                                                c=2)
        ui.Button(self.copyright_entry, text=_("OK"), 
                    cmd=self._set_copyright, c=3)   
        self._set_copyright()
                                             
    def set_up_chart_title(self):
        self.chart_title=ui.StringVar() #set below, in _set_chart_title
        title_grid={'r':0, 'c':1}
        self.titleframe=ui.Frame(self.frame, r=0, c=1, sticky='ew')
        self.title_label=ui.Label(self.titleframe, textvariable=self.chart_title, 
                                    font='title', **title_grid)
        self.title_label.bind("<Button-1>",self.edit_title)

        # Entry Fields (Hidden by default)
        self.title_entry=ui.Frame(self.titleframe, **title_grid)
        self.title_entry_field=ui.EntryField(self.title_entry, 
                                            textvariable=self.chart_title,
                                            width=len(self.chart_title.get()),
                                            c=0)
        
        ui.Button(self.title_entry, text=_("OK"), 
                    cmd=self._set_chart_title, c=3)
        self._set_chart_title()
    def __init__(self, parent, **kwargs):
        title=_("Alphabet Chart UI for Glyph Ordering and Selection")
        log.info(f"Running {title}")
        self.parent=parent
        # Data attributes (order, exids, exobjs, etc.) must already be set
        # by AlphabetChartData.init_chart_data() before this is called.
        if not self.hide_vars:
            # Fallback: set up hide_vars if not already done by task class
            self.hide_vars={g:ui.BooleanVar(value=False) for g in self.order}
            for i in self.hide_vars.values():
                i.trace_add('write', self.update_shown)
        super(OrderAlphabetUI,self).__init__(parent,title=title,withdrawn=True)
        self.mainwindow=True
        self.set_up_chart_title()
        self.set_up_copyright()
        self.alphabet_config()
        self.chart_config()
        self._show_pictured_only() # calls update_shown>reflow_chart>?show_chart
        self.deiconify()
        self.save_settings()
class SelectFromPicturableWords(ui.Window):
    """This allows users to select a picturable word for one grapheme"""
    def set_up_images(self):
        # The caller (__init__) owns the "Loading…" wait dialog that covers the
        # window through the whole build; here we just load/scale each image and
        # report progress (waitprogress no-ops if no dialog is active). Senses
        # whose image won't load are dropped.
        examples=self.examples.copy()
        total=len(examples)
        for n,i in enumerate(examples):
            self.waitprogress(n*100//total if total else 100)
            if getimagelocationURI(i):
                # print(f"no image for {i.id}!")
                self.examples.remove(i)
            else:
                i.image.scale(1,pixels=100,scaleto='height')
    def select(self,x,event=None):
        log.info("select-words: selected %s",x)
        self.selected=x
        # HAND BACK THE OBJECT, not just the id. The caller used to re-look the
        # id up in db.sensedict, which returns a DIFFERENT sense object for the
        # same id — one whose illustrationvalue() is empty, so the chart then
        # reported "No illustration value" for a word whose picture this very
        # window had just displayed (Kent 2026-07-31). The senses here come from
        # alphabet.senses_for_glyph and are filtered on illustrationvalue(), so
        # this object is known to have both the illustration and the compiled
        # image.
        self.selected_sense=getattr(self,'_by_id',{}).get(x)
        self.destroy()
        self.parent.deiconify
    def __init__(self, parent, db, glyph, ps=None):
        try:
            _
        except NameError:
            def _(x):
                return x
        self.imgdir=db.imgdir
        title=_("Alphabet Chart UI for Word Selection")
        super(SelectFromPicturableWords,self).__init__(parent,
                                                        title=title,
                                                        withdrawn=True)
        # Show ONLY words VERIFIED into this glyph's group. We deliberately do NOT
        # fall back to an orthographic scan: the orthography is still in
        # development, so trusting it would surface words that aren't actually in
        # the verified group. The resolver and glyph_members live on the Alphabet
        # instance (program.alphabet) — NOT on the chart/comparison page that
        # opened this window. If there's no alphabet data at all, that's a real
        # gap (nothing sorted yet), surfaced to the user below — never guessed.
        # Find `program` robustly. This window is opened from BOTH the chart
        # (parent = AlphabetChart, has .program) and the booklet (parent =
        # PageFrameUI, whose .program is NOT set — its program lives on
        # PageFrameUI.parent). self.program also isn't reliably set on this window
        # yet. The always-present source is the root toplevel, which carries the
        # App (program) for every window in the tree.
        program=(getattr(self,'program',None)
                or getattr(parent,'program',None)
                or getattr(self._root(),'program',None))
        alphabet=getattr(program,'alphabet',None)
        # Resolve VERIFIED members only (never guess from in-development
        # orthography), and diagnose precisely WHY a glyph has nothing to show so
        # the user/log is never left with an ambiguous "can't determine".
        # self._diag = (kind, n_members, n_verified); kinds:
        #   'no_alphabet' — no sort data/resolver reachable at all
        #   'no_members'  — glyph has no recorded sort members (shouldn't happen)
        #   'unverified'  — members exist but none are verified yet
        #   'no_picture'  — verified words exist but none has an illustration
        #   'ok'          — words to show
        verified=[]
        if alphabet is None or not hasattr(alphabet,'senses_for_glyph'):
            self._diag=('no_alphabet',0,0)
            log.error("select-words[%s]: no Alphabet resolver on program "
                    "(program=%s, alphabet=%s) — cannot resolve verified words; "
                    "NOT guessing from orthography.",
                    glyph,type(program).__name__,type(alphabet).__name__)
        else:
            members=alphabet.glyph_members().get(str(glyph),set())
            verified=alphabet.senses_for_glyph(glyph)
            log.info("select-words[%s]: %d glyph member(s), %d verified sense(s)",
                    glyph,len(members),len(verified))
            if not members:
                self._diag=('no_members',0,0)
            elif not verified:
                self._diag=('unverified',len(members),0)
            else:
                self._diag=('ok',len(members),len(verified))
        # Keep only picturable words (a word form + an illustration), de-duped,
        # sorted by word for a stable display.
        self.examples=[]; seen=set()
        for i in verified:
            if (i.entry.lcvalue() and i.illustrationvalue()
                    and id(i) not in seen):
                seen.add(id(i)); self.examples.append(i)
        self.examples.sort(key=lambda i: i.entry.lcvalue().casefold())
        if self._diag[0]=='ok' and not self.examples:
            self._diag=('no_picture',self._diag[1],self._diag[2])
        log.info("select-words[%s]: %d picturable (diag=%s)",
                glyph,len(self.examples),self._diag[0])
        # Build-then-show: keep a "Loading…" dialog over the (withdrawn) window
        # while images load and the button grid is built — slow on XWayland — then
        # reveal the finished window under cover (waitdone does update()+deiconify).
        # Avoids the blank-window-then-trickle-in paint.
        self.wait(_("Loading words for ‘{glyph}’…").format(glyph=glyph),
                    thenshow=True)
        try:
            self.set_up_images()
            optionlist=[{'code':i.id,
                        'name':i.entry.lcvalue(),
                        'image':i.image.scaled}
                        for i in self.examples
                        if hasattr(i,'image')]
            # id -> the very sense object shown, so select() can return it
            self._by_id={i.id:i for i in self.examples if hasattr(i,'image')}
            ui.Label(self.frame,text=title,font='title',c=0,r=0)
            if optionlist:
                ui.Label(self.frame,text=_("Select a word to exemplify ‘{glyph}’").format(glyph=glyph),
                        c=0,r=1)
                ui.ScrollingButtonFrame(self.frame,
                                optionlist=optionlist,
                                command=self.select,
                                compound='left',
                                c=0,r=2
                                )
            else:
                kind,nmembers,nverified=self._diag
                if kind=='no_alphabet':
                    msg=_("Can’t determine verified words for ‘{glyph}’ — no sort "
                        "data is loaded. Sort and verify this letter’s group(s) "
                        "first.").format(glyph=glyph)
                elif kind=='no_members':
                    msg=_("No sort members are recorded for ‘{glyph}’ yet "
                        "(unexpected if you’ve macrosorted it). Sort/macrosort "
                        "this letter first.").format(glyph=glyph)
                elif kind=='unverified':
                    msg=_("‘{glyph}’ has {n} sorted group(s), but none is verified "
                        "yet. Verify the group(s), then come back.").format(
                        glyph=glyph,n=nmembers)
                else:  # 'no_picture'
                    msg=_("‘{glyph}’ has {n} verified word(s), but none has a "
                        "picture.").format(glyph=glyph,n=nverified)
                ui.Label(self.frame,text=msg,c=0,r=1)
        finally:
            self.waitdone()
def getimagelocationURI(sense):
    if hasattr(sense,'image') and isinstance(sense.image,ui.Image):
        return
    di=sense.illustrationURI(local_only=True) #images are data
    if file.exists(di):
        try:
            sense.image=ui.Image(di)
        except Exception as e:
            # This was a BARE `except: return 1` — the only branch here with no
            # output at all, so a word silently became "not picturable" and the
            # chart reported `0 picturable (diag=no_picture)` with nothing in
            # the log OR the terminal (Kent 2026-07-31, on a PNG that opens and
            # compiles fine standalone). Image.__init__ catches its own OPEN
            # failure but calls compile() outside that try, so a PhotoImage
            # failure propagates out of the constructor to here. Say which.
            log.error("Image for %s (%s) failed to build: %s: %s",
                      getattr(sense,'id','?'), di, type(e).__name__, e)
            return 1
    elif not sense.illustrationvalue():
        # log, not print: these two were the only account of WHY a word has no
        # picture, and going to stdout in a GUI app meant they were lost.
        log.error("No illustration value for %s (no picture for this word).",
                  getattr(sense,'id','?'))
        return 1
    else:
        log.error("Illustration for %s is %r, which does not exist on this "
                  "machine (illustrationvalue=%r).",
                  getattr(sense,'id','?'), str(di), sense.illustrationvalue())
        return 1
if __name__ == '__main__':
    try:
        _
    except:
        def _(x):
            return x
    filename="/home/kentr/Assignment/Tools/WeSay/Demo_en/Demo_en.lift"
    program={'name':'Alphabet UI module',
            'theme':'highcontrast',
            'db':lift.LiftXML(filename),#This provides imgdir and analang
        }
    r=ui.Root(program)
    r.title(_('Alphabet Chart UI'))
    exids={"'": None, '-': None, 'B': None, 'I': None, 'O': None, 'P': None, 'a': 'face_50e60901-8869-495f-97cf-b9be6173f6b3', 'ai': None, 'au': None, 'ay': None, 'b': 'beard_4ad57748-4eab-49bd-ad58-72cf41e653bd', 'bb': None, 'c': 'cheek_3fb09846-1194-42a5-ac75-a48eeb9541f9', 'cc': None, 'ch': 'chest_0e7b3795-5a08-40c8-8b23-02f5879e7a3a', 'ck': None, 'ckw': None, 'd': 'body_791094f2-a82b-4650-81d8-c3b6145d2be4', 'dd': None, 'dw': None, 'e': 'neck_73d0f72c-abb2-4e6c-ac0e-122907026b06', 'ea': 'heart_626ba0f2-debb-40c2-92bd-2b0b819c28bb', 'eau': None, 'ee': None, 'ei': 'vein_56c65965-1cbe-4502-8479-fe5551b993cb', 'ey': None, 'f': None, 'ff': None, 'g': 'leg_0d765545-ed2a-4f74-aa37-4a5b7cd4b471', 'gg': None, 'gh': 'thigh_20efd25d-d864-465a-bb96-1dd47ffcef76', 'gn': None, 'gu': 'tongue_f62b2bdc-dad7-4800-9707-197bfebe108e', 'gw': None, 'h': 'hair (of head)_cfd6d8be-fe86-4b3b-9002-f0f59c89c162', 'hh': None, 'hw': None, 'i': None, 'ie': None, 'j': None, 'k': 'knee_150923de-c9a0-42b6-8106-ec01281ee523', 'kw': None, 'l': None, 'll': None, 'lw': None, 'm': None, 'mb': None, 'mm': None, 'mp': None, 'n': 'nose_c6327beb-5bb7-4ce5-9def-078dedbb79da', 'nd': None, 'nk': None, 'nn': None, 'nt': None, 'nw': None, 'ny': None, 'o': None, 'oa': None, 'oe': None, 'oi': None, 'oo': None, 'ou': None, 'ow': None, 'p': None, 'ph': None, 'pp': None, 'pt': None, 'q': None, 'qu': None, 'r': None, 'rh': None, 'rr': None, 'rw': None, 's': None, 'sc': None, 'sh': None, 'sl': None, 'ss': None, 'sw': None, 't': None, 'tch': None, 'th': None, 'thw': None, 'ts': None, 'tt': None, 'tw': None, 'u': None, 'ue': None, 'v': 'navel_d29fffce-fe19-474b-bd16-9e54058d1156', 'w': 'waist_358ed3cb-7f89-47a1-9d08-de6cd7416183', 'wh': None, 'x': None, 'y': None, 'yi': None, 'yw': None, 'z': None, 'zl': None, 'é': None}
    from backend.core.alphabet import AlphabetChartData
    class _TestChart(AlphabetChartData, OrderAlphabetUI):
        def __init__(self, parent, program, **kwargs):
            self.program = program
            self.init_chart_data(**kwargs)
            from frontend import ui as _ui
            self.hide_vars = {g: _ui.BooleanVar(value=False) for g in self.order}
            for i in self.hide_vars.values():
                i.trace_add('write', self.update_shown)
            OrderAlphabetUI.__init__(self, parent)
    _TestChart(r, program=program, exids=exids)
    r.mainloop()
    sys.exit()
