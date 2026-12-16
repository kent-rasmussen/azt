#!/usr/bin/env python3
# coding=UTF-8
"""This module controls manipulation of LIFT files and objects"""
""""(Lexical Interchange FormaT), both for reading and writing"""
from utilities import logsetup
log=logsetup.getlog(__name__,loglevel='DEBUG')
# logsetup.setlevel('INFO',log) #for this file
# try:
#     from lxml import etree as ET
#     log.info("using lxml to parse XML")
#     lxml=True
# except:
from utilities.i18n import _
log.info(_("using xml.etree to parse XML"))
lxml=False
# from xmletfns import * # from xml.etree import ElementTree as ET
from utilities import xmletfns as et
from utilities import xmlfns, file, rx
from utilities.error_handler import notify_user as NotifyUser
import sys
import pathlib
import threading
import shutil
import datetime
import re #needed?
import os
# import rx
import time #save-cost instrumentation (Lift._log_save_cost)
import ast #For string list interpretation
import copy
import collections
from backend import langtags
# Text words (one entry per occurrence in a text; backend/core/text_lexicon.py):
PHRASE_TRAIT='text-phrase'  # on the example holding the word's phrase; value: phrase guid
CAREFUL_TRAIT='careful-speech'  # on the example holding the word said again on its own; value: date recorded
SAMESORT_TRAIT='sameSort'   # on a sense; value: the id of the set it sorts with
"""This returns the root node of an ElementTree tree (the entire tree as
nodes), to edit the XML."""
class Object(object):
    pass
# class TreeParsed(object):
#     def __init__(self, lift):
#         self=Tree(lift).parsed
#         log.info(self.glosslang)
#         Tree.__init__(self, db, guid=guid)
def _profile_if_asked(name,fn,*a):
    """Run `fn`, and under `--profile-load` say where its time went.

    A SWITCH, not a guess. The per-step timing put 2.23s of the LIFT load
    inside `getentries` and stopped there, and this item's own history says
    what happens next if I keep adding timers by intuition: two of the three
    original finds were guessed wrong from reading before a measurement
    named them. cProfile names the function in one run.

    Temporary, with the rest of the DIAG-liftload instrumentation — see
    the rescan-instead-of-grouping item.
    """
    if '--profile-load' not in sys.argv:
        return fn(*a)
    import cProfile, pstats, io as _sio
    pr=cProfile.Profile()
    pr.enable()
    try:
        return fn(*a)
    finally:
        pr.disable()
        s=_sio.StringIO()
        pstats.Stats(pr,stream=s).sort_stats('tottime').print_stats(20)
        log.info("DIAG-liftload profile of %s:\n%s",name,s.getvalue())
def _safe_attrib_value(value,where=''):
    """One attribute value, guaranteed to be a string ElementTree will escape.

    THE HAZARD, found the hard way (Kent 2026-08-26). ElementTree escapes
    attribute values in `_escape_attrib`, which is written as:

        try:
            if "&" in text: ...
            if '"' in text: text=text.replace('"','&quot;')
        except (TypeError, AttributeError):
            _raise_serialization_error(text)

    Hand it a TUPLE and `"&" in text` is a MEMBERSHIP test, not a substring
    test — it returns False and raises nothing. Every check is skipped, the
    tuple comes back untouched, and the serializer then writes
    `" %s=\\"%s\\"" % (name, value)`, i.e. `str(tuple)` — Python's repr, with
    Python's own quote-switching. So a tuple whose member contains `'` is
    emitted as raw `"` INSIDE a `"`-delimited attribute, and the file stops
    being well-formed. Silently: nothing raises, at set time or at write time.

    That is exactly how `<trait name="Noun-infl-class" value="(('ngom', 'li'),
    ('ngombi', "'"))" />` reached a production lexicon.

    So: refuse CONTAINERS, whose repr is not a defined interchange format and
    which only `literal_eval` can read back — serialise those deliberately at
    the call site (see `utilities.affixset_to_str`). Coerce scalars, since
    `str(2)` is unambiguous, but log it: it still means someone skipped the
    decision about how their data is stored."""
    if isinstance(value,str):
        return value
    if isinstance(value,(list,tuple,dict,set,frozenset)):
        raise TypeError("LIFT attribute values must be strings; got {} ({!r})"
                "{}. Serialise it at the call site.".format(
                    type(value).__name__,value,' in <%s>'%where if where else ''))
    if value is None:
        return value #ElementTree's own business; not our repr hazard
    log.info("coercing %s %r to str for a LIFT attribute%s",
                type(value).__name__,value,' in <%s>'%where if where else '')
    return str(value)
def _safe_attrib(attrib,tag=''):
    """Every value in an attrib dict, checked. Node creation and attribute
    updates both route through here, because `myvalue` alone was not enough:
    `annotationvalue` builds an Annotation directly when one doesn't exist yet,
    and `annotationsupdate` calls `.set()` and the Node constructor with values
    straight out of a dict."""
    if not isinstance(attrib,dict):
        return attrib
    return {k:_safe_attrib_value(v,tag) for k,v in attrib.items()}
class Error(Exception):
    """Base class for exceptions in this module."""
    pass
class BadParseError(Error):
    def __init__(self, filename):
        self.filename = filename
class LiftXML(object): #fns called outside of this class call self.nodes here.
    """This should maybe be subclassed under XML, from xmletfns"""
    """The job of this class is to expose the LIFT XML as python object
    attributes. Nothing more, not thing else, should be done here."""
    language_codes={'analangs':'', #no code for analysis language
            'audiolangs':langtags.audio_code,
            'phoneticlangs':langtags.phonetic_code,
            'tonelangs':langtags.tone_code,
            'machine':langtags.machine_transcription_code
        }
    def __init__(self, filename, analang=None, tostrip=False):
        log.info(f"LiftXML init: filename={filename}, analang={analang}, tostrip={tostrip}")
        # analang is optional because we don't always care (CAWL).
        self.debug=False
        self.set_filename(filename)
        self.urls={} #store urls generated
        """Problems reading a valid LIFT file are dealt with in main.py"""
        try:
            self.read() #load and parse the XML file. (Should this go to check?)
        except Exception as e:
            # The bare `except Exception: raise BadParseError(...)` threw the real
            # error away — message, line and column with it — so a file that
            # wouldn't parse said nothing about WHY (Kent 2026-08-26, after a
            # `git checkout HEAD -- <lift>` still failed to load).
            self._log_parse_failure(e)
            if self._repair_unparseable(e):
                self.read() #repaired in place and verified; carry on
            else:
                raise BadParseError(self.filename)
        self.getglosslangs() #sets: self.glosslangs
        # self.word_list_n_attr='cawln' #make this configurable
        self.word_list_field_name='SILCAWL' #make this configurable
        if tostrip: #stop here, if this is a template read
            return 
        self.init_post_analang(analang)
    def init_post_analang(self,analang): #will fail on no analang
        backupbits=[self.filename,'_',
                    str(datetime.datetime.now(datetime.UTC))[10:], #once/day
                    '.txt']
        self.backupfilename=''.join(backupbits)
        """I should skip some checks in certain cases, like working 
        with the CAWL template
        self.get_langs should work for Demo databases, or 
        for new langauges from template."""
        # TEMPORARY per-step timing — REMOVE WITH the rescan-instead-of-
        # grouping item, as the matching lines in langtags.Languages.__init__
        # are. This whole sequence sits inside ONE gap in the boot profile
        # (3.1s on 2026-09-14, down from 4.2s), so the log can say the load
        # is slow and not which of fifteen steps is slow — and reading to
        # guess which has already been wrong twice on this item. Anything
        # under 50ms stays quiet, so the log names only what matters.
        def _step(name,fn,*a):
            t0=time.perf_counter()
            r=fn(*a)
            dt=time.perf_counter()-t0
            if dt > 0.05:
                log.info("DIAG-liftload %-26s %6.2fs",name,dt)
            return r
        _step('get_langs',self.get_langs,analang) #sets: self.analangs, self.audiolangs
        _step('getentries',_profile_if_asked,'getentries',self.getentries) #need self.analang by here
        _step('getsenses',self.getsenses)
        _step('getpss',self.getpss) #all ps values, in a prioritized list
        _step('slicebyerror',self.slicebyerror)
        _step('load_ps_profiles',self.load_ps_profiles)
        _step('slicebyid',self.slicebyid)
        _step('slicebylx',self.slicebylx)
        _step('slicebylc',self.slicebylc) #was 1.14s; one pass since 2026-09-14
        #the following should probably replaced by getsenseidsbyps everywhere
        """These three get all possible langs by type"""
        _step('legacylangconvert',self.legacylangconvert) #update from any old language forms to xyz-x-py
        _step('getentrieswanalangdata',self.getentrieswanalangdata) #sets: self.(n)entriesw(lexeme|citation)data
        _step('getsenseswglosslangdata',self.getsenseswglosslangdata) #sets: self.nsensesw(gloss|defn)data
        #HERE
        _step('getfieldnames',self.getfieldnames) #sets self.fieldnames (of entry)
        _step('getsensefieldnames',self.getsensefieldnames) #sets self.sensefieldnames (fields of sense)
        _step('legacyverificationconvert',self.legacyverificationconvert) #data to form nodes (no name changes)
        _step('getfieldswsoundfiles',self.getfieldswsoundfiles) #sets self.nfields & self.nfieldswsoundfiles
        log.info(_("Working on {file} with {nguids} entries, with lexeme data counts: {lex_counts}, "
                   "citation data counts: {citation_counts} and {nsenseids} senses")
                .format(file=self.filename, nguids=self.nguids, lex_counts=self.nentrieswlexemedata,
                        citation_counts=self.nentrieswcitationdata, nsenseids=self.nsenseids))
        log.info(_("Found gloss data counts: {gloss_counts}, definition counts: {def_counts}")
                .format(gloss_counts=self.nsenseswglossdata, def_counts=self.nsenseswdefndata))
        #This may be superfluous:
        _step('getsenseidsbyps',self.getsenseidsbyps) #sets: self.senseidsbyps and self.nsenseidsbyps
        _step('get_senses_by_word_list_n',self.get_senses_by_word_list_n)
        """This is very costly on boot time, so this one line is not used:"""
        # self.getguidformstosearch() #sets: self.guidformstosearch[lang][ps]
        self.lcs=_step('citations',self.citations)
        self.lxs=_step('lexemes',self.lexemes)
        _step('getlocations',self.getlocations)
        self.defaults=[ #these are lift related defaults
                    'analang',
                    'glosslangs',
                    'audiolang'
                ]
        _step('slists',self.slists) #sets: self.c self.v, not done with self.segmentsnotinregexes[lang]
        _step('extrasegments',self.extrasegments) #tell me if there's anything not in a V or C regex.
        # self.findduplicateforms()
        self.findduplicateexamples()
        """Think through where this belongs; what classes/functions need it?"""
        self.morphtypes=self.getmorphtypes()
        self.get_audiodir()
        self.get_imgdir()
        self.get_reportdir()
        log.info(_("Language initialization done."))
    def set_filename(self,filename):
        self.filename=str(filename)
        log.info("Set LIFT XML filename: {}".format(self.filename))
        self.lift_home=file.getparent(filename)
    def get_img_resolver(self):
        # This is used in illustrationURI, if illustrationvalue() 
        # is not both set and present, and if not local_only=True
        if not getattr(self,'_img_resolver',None):
            if self.word_list_field_name=='SILCAWL':
                from io_put.images_CAWL import CAWLImageResolver
                #self.lift_home here is just used to cache location data.
                self._img_resolver=CAWLImageResolver(self.lift_home)
            else:
                raise ValueError("No image resolver for "
                            f"{self.word_list_field_name}")
        return self._img_resolver
    def tonelangname(self,lang=None,machine=False):
        try:
            assert self.analang == lang, "Not asking for analang"
            bits=[self.tonelang]
        except (AttributeError,AssertionError):
            bits=[lang if lang else self.analang,langtags.tone_code]
        if machine:
            bits+=[langtags.machine_transcription_code]
        return ''.join(bits)
    def audiolangname(self,lang=None,machine=False): #machine just keeps compatability
        try:
            assert self.analang == lang, "Not asking for analang"
            return self.audiolang
        except (AttributeError,AssertionError):
            bits=[lang if lang else self.analang,langtags.audio_code]
            return ''.join(bits)
    def phoneticlangname(self,lang=None,machine=False):
        try:
            assert self.analang == lang, "Not asking for analang"
            bits=[self.phoneticlang]
        except (AttributeError,AssertionError):
            bits=[lang if lang else self.analang,langtags.phonetic_code]
        if machine:
            bits+=[langtags.machine_transcription_code]
        return ''.join(bits)
    def get_audiodir(self):
        self.audiodir=file.getaudiodir(self.lift_home)
        for s in self.senses:
            for fp in list(s.fields.values())+list(s.examples.values()): #dicts
                if self.audiolang in fp.forms:
                    try:
                        filename=fp.textvaluebylang(self.audiolang)
                        totry=file.getdiredurl(self.audiodir,filename)
                        assert file.exists(totry)
                        log.info(_("Found {file_url_totry}; assuming audiodir={audiodir}")
                                .format(file_url_totry=totry, audiodir=self.audiodir))
                        return
                    except Exception:  # any candidate failure -> try the next
                        # log.info(f"Exception: {e}")
                        pass
        log.info(_("No audio found in audiodir={audiodir}, but will put new audio "
                "there; if your audio is elsewhere, fix this.").format(audiodir=self.audiodir))
    def get_imgdir(self):
        """This method simply looks for images where expected, to confirm
        that at least one is found there, before reporting the directory."""
        self.imgdir=file.getimagesdir(self.lift_home)
        for s in self.senses:
            try:
                totry=file.getdiredurl(self.imgdir,s.illustrationvalue())
                assert file.exists(totry)
                log.info(_("Found {file_url_totry}; assuming imgdir={imgdir}")
                        .format(file_url_totry=totry, imgdir=self.imgdir))
                return
            except Exception:  # any candidate failure -> try the next
                # log.info(f"Exception: {e}")
                pass
        log.info(_("No images found in imgdir={imgdir}, but will put new images "
                "there; if your images are elsewhere, fix this.").format(imgdir=self.imgdir))
    def get_reportdir(self):
        self.reportdir=file.getreportdir(self.lift_home)
    def convert_langtag(self,current_lang,new_lang,new_already_ok=False):
        """This method is only for established databases who need to change
        langauge codes, typically because of an error or underdifferentiated
        code. It will only be available by manual calling in this module, not anywhere in the UI —at least until I can come up with a way to prevent
        its abuse.
        """
        def targets(code):
            target_nodes=[i for i in
                            self.nodes.findall(f".//*[@lang='{code}']")]
            log.info(f'Found {len(target_nodes)} target nodes with language {code=}.')
            return target_nodes
        def move_and_report(cur,new):
            targets(new)
            for n in targets(cur):
                n.set('lang',new)
            targets(cur)
            targets(new)
        present_langs=[i.get('lang') for i in self.nodes.findall(".//*[@lang]")]
        lang_stats=collections.Counter(present_langs).most_common()
        langs=set(present_langs)
        if current_lang in self.glosslangs:
            log.error(_("‘{lang}’ is a gloss lang! ({langs})!").format(lang=current_lang, langs=self.glosslangs))
            return
        if current_lang == new_lang:
            log.error(_("‘{new}’ is the same as ‘{current}’!")
                .format(new=new_lang, current=current_lang))
            return
        if current_lang not in langs:
            log.error(_("‘{current}’ not in langs={langs}!")
                    .format(current=current_lang, langs=langs))
            return
        if new_lang in langs and not new_already_ok:
            log.error(_("‘{new}’ already in langs={langs}!")
                    .format(new=new_lang, langs=langs))
            return
        log.info(_("found ‘{current}’, and not ‘{new}’ in langs={langs}.")
                .format(current=current_lang, new=new_lang, langs=langs))
        for fn in [None,self.tonelangname,
                    self.audiolangname,
                    self.phoneticlangname,
                    profilelang]:
            if fn:
                move_and_report(fn(current_lang),fn(new_lang))
                move_and_report(fn(current_lang,machine=True),
                                fn(new_lang,machine=True))
            else:
                move_and_report(current_lang,new_lang)
    def retarget(self,urlobj,target,showurl=False):
        k=self.urlkey(urlobj.kwargs)
        urlobj.kwargs['retarget']=target
        k2=self.urlkey(urlobj.kwargs)
        if k2 not in self.urls:
            self.urls[k2]=copy.deepcopy(urlobj)
            self.urls[k2].retarget(target)
        if showurl:
            log.info("URL for retarget: {}".format(self.urls[k2].url))
        return self.urls[k2]
    def urlkey(self,kwargs):
        kwargscopy=kwargs.copy() #for only differences that change the URL
        kwargscopy.pop('showurl',False)
        k=tuple(sorted([(str(x),str(y)) for (x,y) in kwargscopy.items()]))
        return k
    def get(self, target, node=None, **kwargs):
        """This method calls for a URL object, if it's not already there.
        Followup methods include
            LiftURL.get() on that object: to get the desired text/attr/node
            lift.retarget(): to move from one url to a parent (e.g., the sense
                node containing a found example) before LiftURL.get() again
        get entries: lift.get("entry").get()
            lift.get("entry".get('guid'))
        get senses: lift.get("sense").get()
            lift.get("sense".get('senseid'))
        get *all* pss: lift.get("ps").get('value')
        Never ask for just the form! give the parent, to get a particular form:
        lift.get("lexeme/form").get('text')
        lift.get("example/form").get('text')
        lift.get("example/translation/form").get('text')
        lift.get("citation/form").get('text')
        just 1 of each pss: dict.fromkeys(lift.get("ps").get('value'))
        get tone value (from example):
            lift.get("example/tonefield/form/text",location=location).get('text')
        get tone value (from sense, UF):
        lift.get('toneUFfield/form/text', senseid=senseid).get('text')
        lift.get('sense/toneUFfield/form/text', senseid=senseid).get('text')
        location: lift.get('locationfield', senseid=senseid).get('text')
        """
        if node is None:
            node=self.nodes
        what=kwargs.get('what','node')
        path=kwargs.get('path',[])
        if type(path) is not list:
            path=kwargs['path']=[path]
        showurl=kwargs.get('showurl',False)
        kwargs['target']=target # we want target to be kwarg for LiftURL
        k=self.urlkey(kwargs)
        if k not in self.urls:
            if showurl:
                log.debug("Calling LiftURL with {}".format(kwargs))
            self.urls[k]=LiftURL(base=node,**kwargs) #needs base and target to be sensible; attribute?
        else:
            log.log(4,"URL key found: {} ({})".format(k,self.urls[k].url))
            if self.urls[k].base == node:
                log.log(4,"Same base {}, moving on.".format(node))
            else:
                log.log(4,"Different base of same tag ({}; {}≠{}), rebasing."
                                    "".format(node.tag,self.urls[k].base,node))
                self.urls[k].rebase(node)
        if showurl:
            log.info("Using URL {}".format(self.urls[k].url))
        return self.urls[k] #These are LiftURL objects
    def makenewguid(self):
        from random import randint
        log.info("Making a new unique guid")
        """f'{int:x}:' gives int in lowercase hexidecimal"""
        def gimmeint():
            return f'{randint(0, 15):x}'
        def rxi(y):
            o=''
            for i in range(y):
                o+=gimmeint()
            return o
        allguids=list(self.guids)+list(self.senseids)
        guid=allguids[0]
        while guid in allguids:
            guid=rxi(8)+'-'+rxi(4)+'-'+rxi(4)+'-'+rxi(4)+'-'+rxi(12)
        return guid
    def addentry(self, showurl=False, **kwargs):
        # kwargs are ps, analang, glosslang, langform, glossform,glosslang2,
        # glossform2
        log.info("Adding an entry")
        self.makenewguid()
        guid=senseid=self.makenewguid()
        while guid == senseid:
            senseid=self.makenewguid()
        log.info('newguid: {}'.format(guid))
        log.info('newsenseid: {}'.format(senseid))
        now=getnow()
        analang=kwargs['analang']
        entry=et.SubElement(self.nodes, 'entry', attrib={
                                'dateCreated':now,
                                'dateModified':now,
                                'guid':guid,
                                'id':(kwargs['form'][analang]+'_'+str(guid))
                                })
        lexicalunit=et.SubElement(entry, 'lexical-unit', attrib={})
        """Just adding citation, not lexeme forms, with this function,
        though we need the lexeme field (above) to be there"""
        # form=et.SubElement(lexicalunit, 'form',
        #                                 attrib={'lang':analang})
        # text=et.SubElement(form, 'text')
        # text.text=kwargs['form'][analang]
        """At some point, I'll want to distinguish between these two"""
        citation=et.SubElement(entry, 'citation', attrib={})
        form=et.SubElement(citation, 'form', attrib={'lang':analang})
        text=et.SubElement(form, 'text')
        text.text=kwargs['form'][analang]
        del kwargs['form'][analang] #because we're done with this.
        sense=et.SubElement(entry, 'sense', attrib={'id':senseid})
        grammaticalinfo=et.SubElement(sense, 'grammatical-info',
                                            attrib={'value':kwargs['ps']})
        definition=et.SubElement(sense, 'definition')
        for glosslang in kwargs['form']: #now just glosslangs
            form=et.SubElement(definition, 'form',
                                attrib={'lang':glosslang})
            text=et.SubElement(form, 'text')
            text.text=kwargs['form'][glosslang]
            gloss=et.SubElement(sense, 'gloss',
                                attrib={'lang':glosslang})
            text=et.SubElement(gloss, 'text')
            text.text=kwargs['form'][glosslang]
        self.write()
        """Since we added a guid and senseid, we want to refresh these"""
        self.getguids()
        self.getsenseids()
        return senseid
    def evaluatenode(self,node):
        if node is None:
            log.info("Sorry, this didn't return a node: {}".format(node))
            return
        if node.text is not None:
            try:
                l=ast.literal_eval(node.text)
            except SyntaxError: #if the literal eval doesn't work, it's a string
                l=node.text
            if type(l) != list: #in case eval worked, but didn't produce a list
                log.log(2,"One item: {}; {}".format(l, type(l)))
                l=[l,]
        else:
            log.log(2,"empty verification list found")
            l=list()
        return l
    """Make this a class!!!"""
    def legacylangconvert(self):
        formnodes=self.nodes.findall(".//form")
        formlangs=set([i.get('lang') for i in formnodes])
        langs=self.analangs+self.glosslangs
        langs=set([i for i in langs if i])
        log.info("looking to convert pylangs for {}".format(langs))
        for lang in langs:
            for flang in pylanglegacy(lang),pylanglegacy2(lang):
                if flang in formlangs:
                    log.info("Found {}; converting to {}".format(flang,
                                                        pylang(lang)))
                    for n in self.nodes.findall(".//form[@lang='{}']"
                                                "".format(flang)):
                        # log.info("{}; {}".format(n.tag,n.attrib))
                        n.set('lang',pylang(lang))
    def modverificationnode(self,senseid,vtype,ftype,analang,**kwargs):
        """I think this is obsolete"""
        # use self.verificationtextvalue(profile,ftype,lang=None,value=None)
        """this node stores a python symbolic representation, specific to an
        analysis language"""
        showurl=kwargs.get('showurl')
        add=kwargs.get('add',None)
        rms=kwargs.get('rms',[])
        addifrmd=kwargs.get('addifrmd',False) #not using this anywhere; point?
        textnode, fieldnode, sensenode=self.addverificationnode(
                                            senseid,vtype,ftype,analang)
        # prettyprint(textnode)
        # prettyprint(fieldnode)
        l=self.evaluatenode(textnode) #this is the python evaluation of textnode
        # log.info("l (before): {}>".format(l))
        # prettyprint(textnode)
        changed=False
        i=len(l)
        for rm in rms:
            if rm != None and rm in l:
                i=l.index(rm) #be ready to replace
                l.remove(rm)
                changed=True
        if (add != None and add not in l #if there, v-if rmd, or not changing
                and (addifrmd == False or changed == True)):
            l.insert(i,add) #put where removed from, if done.
            changed=True
        textnode.text=str(l)
        # log.info("l (after): {}> (changed: {})".format(l,changed))
        # prettyprint(textnode)
        if changed:
            self.updatemoddatetime(senseid=senseid,write=kwargs.get('write'))
        # log.info("Empty node? {}; {}".format(textnode.text,l))
        if not l:
            log.debug("removing empty verification node from this sense")
            sensenode.remove(fieldnode)
        # else:
        #     log.info("Not removing empty node")
    def getverificationnodevaluebyframe(self,senseid,vtype,ftype,analang,frame):
        # use self.verificationtextvalue(profile,ftype,lang=None,value=None)
        raise
        # log.info("{}; {}; {}; {}; {}".format(senseid,vtype,ftype,analang,frame))
        nodes=self.getverificationnode(senseid,vtype,ftype,analang)
        vft=nodes[0] #this is a text node
        l=self.evaluatenode(vft) #this is the python evaluation of vf.text
        # log.info("text: {}; vf: {}".format(l,vf.text))
        values=[]
        if l is not None:
            for field in l:
                # log.info("field value: {}".format(field))
                if frame in field:
                    values.append(field)
        return values
    def legacyverificationconvert(self):
        # This is used only on boot, to categorically convert any fields where
        # text was kept in the field, rather than in a form node
        # start_time=time.time() testing only
        nfixed=0
        # This is used in cases where form@lang wasn't specified, so now we make
        # it up, and trust the user can fix if this is guessed wrong
        try:
            assert self.analang
            lang=pylang(self.analang)
        except (AttributeError,AssertionError):
            return #if there is no analang, there are no legacy fields either
        #any verification field, anywhere:
        allfieldnames=[i.get('type') for i in self.nodes.findall(".//field")]
        fieldnames=[i for i in set(allfieldnames) if i and 'verification' in i]
        for fieldname in fieldnames:
            vf=self.nodes.findall(".//field[@type='{}']".format(fieldname))
            for f in vf:
                if not nodehasform(f):
                    nfixed+=1
                    log.info("Found legacy verification node ({}):"
                                "".format(fieldname))
                    et.prettyprint(f)
                    t=f.text
                    f.text=None
                    Node.makeformnode(f,lang=lang,text=t)
                    log.info("Converted to:")
                    et.prettyprint(f)
        # log.info("Found {} legacy verification nodes in {} seconds".format(
        log.info("Found {} legacy verification nodes".format(
                                                    nfixed,
                                                    # time.time()-start_time)
                                                    ))
    def getverificationnode(self,senseid,vtype,ftype,analang):
        raise
        sensenode=node=self.getsensenode(senseid=senseid)
        if node is None:
            log.info("Sorry, this didn't return a node: {}".format(senseid))
            return
        pylang=pylang(analang)
        vf=sensenode.find("field[@type='{} {} verification']/form[@lang='{}']"
                            "/text/../..".format(vtype,ftype,pylang))
        vft=sensenode.find("field[@type='{} {} verification']/form[@lang='{}']"
                            "/text".format(vtype,ftype,pylang))
        return vft,vf,sensenode #textnode, fieldnode, sensenode
    def addverificationnode(self,senseid,vtype,ftype,analang):
        # use self.verificationtextvalue(profile,ftype,lang=None,value=None)
        raise
        # This no longer accounts for legacy fields, as those should be
        # converted at boot.
        vft,vf,sensenode=self.getverificationnode(senseid,vtype,ftype,analang)
        # log.info("vft: {}, vf: {}, sensenode: {}".format(vft,vf,sensenode))
        # prettyprint(vft)
        # prettyprint(vf)
        t=None #this default will give no text node value
        if not isinstance(vft,et.Element): #only then add fields
            # log.info("Empty vft; adding verification field")
            vf=Node(sensenode, tag='field',
                            attrib={'type':"{} {} verification".format(vtype,
                                                                        ftype)})
            vft=vf.makeformnode(lang=pylang(analang),text=t,gimmetext=True)
        return vft,vf,sensenode #textnode, fieldnode, sensenode
    def getentries(self):
        self.entries=[Entry(self.nodes,i,annotationlang=self.annotationlang)
                            for i in self.nodes
                            if i.tag == 'entry']
        # log.info(f"{len(self.entries)=}")
        self.entries=[i for i in self.entries if len(i.sense)]
        self.nentries=len(self.entries)
        # log.info(f"{self.nentries=}")
    def getsenses(self):
        self.senses=[i for j in self.entries for i in j.senses]
        self.nsenses=len(self.senses)
        # log.info(f"{self.nsenses=}")
    def slicebyid(self):
        self.entrydict={i.guid:i for i in self.entries}
        self.sensedict={i.id:i for i in self.senses}
        self.guids=self.entrydict.keys()
        self.nguids=len(self.guids)
        self.senseids=self.sensedict.keys()
        self.nsenseids=len(self.guids)
    def slicebyps(self):
        #This can be converted to by profile in main.py
        self.entriesbyps={ps:[i for i in self.entries
                                if i.sense.psvalue() == ps
                                ]
                            for ps in self.pss
                            }
        self.sensesbyps={ps:[i for i in self.senses if i.psvalue() == ps]
                            for ps in self.pss
                            }
    def get_senses_by_word_list_n(self):
        self.sensesbyword_list_n={s.word_list_n:s for s in self.senses}
    def slicebyps_profile(self,ftype='lc'):
        # Only REAL profiles: skip empty/Invalid. A word with no confirmed/affirmed
        # CV profile has no profile DATA yet, so it isn't sliced (and the segment
        # status board won't list an empty/no-data profile).
        self.sensesbyps_profile={ps:{profile:[i for i in self.sensesbyps[ps]
                                            if i.cvprofilevalue(ftype) == profile]
                                    for profile in {i.cvprofilevalue(ftype)
                                                    for i in self.sensesbyps[ps]}
                                    if profile and profile!='Invalid'
                                    }
                                for ps in self.sensesbyps
                                }
        # log.info(f"{self.sensesbyps_profile=}")
    def get_ps_profiles(self,ftype='lc'):
        """The set of REAL profiles per ps (empty/Invalid excluded — no data)."""
        self.ps_profiles={k:{p for p in (i.cvprofilevalue(ftype) for i in v
                                                if i is not None) #not truth: an
                                                # Element's is its child count
                            if p and p!='Invalid'}
                            for k,v in self.sensesbyps.items()
                            }
        # log.info(f"{self.ps_profiles=}")
    def load_ps_profiles(self,ftype='lc'):
        """Rebuild the ps/profile slices FOR ONE WORD FORM. Every profile here
        is read off the `cvprofile_<ftype>` field, so the whole picture — which
        words have a profile, which profiles exist, what the boards count — is
        relative to `ftype` and has to be rebuilt when the user picks another
        form. It defaulted to 'lc' internally until 2026-09-30, which made
        `Sort.reload_for_word_check` a no-op by construction: the form chooser
        moved and the board never changed. Callers that know the live form pass
        `params.ftype()`; the default is for LIFT load, before params exist.

        Only 'lc' has ever been profiled in any project, so another form gives a
        near-empty picture until it is profiled. That is the honest answer and
        the intended one — better than showing citation data under a Root
        heading."""
        self.slicebyps()
        self.slicebyps_profile(ftype)
        self.get_ps_profiles(ftype)
    @staticmethod
    def _values_by_check(senses,keys,values):
        """{check: {non-empty values}} over `senses`, for every check that
        keys(sense) names on any of them (a check with no values gets an empty
        set; a value under a check no sense names is left out).
        ONE PASS. The comprehensions this replaces re-scanned every sense in
        the slice for each (sense, check) pair — quadratic in the slice — and
        the full status refresh after a profile rename spent ~19s there on
        1700 words (log 2026-11-12 12:13:07). Same result: compared against
        the old form in tests/test_values_by_ps_profile.py."""
        checks=set()
        found={}
        for sense in senses:
            checks.update(keys(sense))
            for c,v in values(sense).items():
                if v:
                    found.setdefault(c,set()).add(v)
        return {check:found.get(check,set()) for check in checks}
    def annotation_values_by_ps_profile(self,ftype='lc'):
        # sort out cvt (e.g., V1 is 'V') later
        # LiftXML., not self.: tests call these with a stand-in `self`.
        return {ps:{profile:LiftXML._values_by_check(
                    self.sensesbyps_profile[ps][profile],
                    lambda s:s.annotationkeysbyftypelang(ftype,self.analang),
                    lambda s:s.annotationvaluedictbyftypelang(ftype,
                                                            self.analang))
                    for profile in self.ps_profiles[ps]
                    if profile
                    }
                for ps in self.ps_profiles
                }
    def verified_groups_by_ps_profile(self,ftype='lc'):
        """Per ps/profile/check, the groups VERIFIED AS A WHOLE — the LIFT-derived
        'done'. A group is verified iff it has members AND every member sense
        carries the matching '<check>=<group>' verification code. That code is
        what a group-verify writes to all members; a plain sort omits it (so a
        word sorted in unverifies the group). A group with no members is absent —
        a group exists only with members. This is kept OUT of the status file so
        it can't go stale (the join-unverifies-siblings bug). Syllable-prep
        ('S') checks are NOT modelled here — their confirmation is per-slice."""
        out={}
        for ps in self.ps_profiles:
            out[ps]={}
            for profile in self.ps_profiles[ps]:
                if not profile:
                    continue
                membership={} # {check: {group: [senses]}}
                codes={}      # id(sense): set(verification codes)
                for sense in self.sensesbyps_profile[ps][profile]:
                    for check,group in sense.annotationvaluedictbyftypelang(
                                            ftype,self.analang).items():
                        if group:
                            membership.setdefault(check,{}).setdefault(
                                                    group,[]).append(sense)
                    codes[id(sense)]=set(
                            sense.verificationtextvalue(profile,ftype))
                checks={}
                for check,groups in membership.items():
                    verified=set()
                    for g,members in groups.items():
                        uncoded=[s for s in members
                                 if (check+'='+g) not in codes[id(s)]]
                        if members and not uncoded:
                            verified.add(g)
                    checks[check]=verified
                out[ps][profile]=checks
        return out
    def tone_values_by_ps_profile(self,frames=None):
        """Tone groups per ps / profile / frame, under the profiles currently
        loaded (load_ps_profiles' form). `frames`, {ps: names}, keeps only the
        frames built on that form: a frame's words are sliced by ITS form's
        profile (Kent, 2026-10-12), so bucketing a plural frame's groups by
        citation profiles files them under slices they do not belong to.
        None keeps every frame, as before."""
        def wanted(ps,check):
            return frames is None or check in frames.get(ps,())
        # One pass per slice (_values_by_check), as annotation_values_by_ps_profile.
        return {ps:{profile:LiftXML._values_by_check(
                    self.sensesbyps_profile[ps][profile],
                    lambda s,ps=ps:[c for c in s.tonevaluedict().keys()
                                    if wanted(ps,c)],
                    lambda s:s.tonevaluedict())
                    for profile in self.ps_profiles[ps]
                    if profile
                    }
                for ps in self.ps_profiles
                }
    def verification_values_by_ps_profile(self):
        # sort out cvt (e.g., V1 is 'V') later
        # STILL HARDCODED TO 'lc', deliberately (2026-09-30). Its siblings above
        # now take an ftype, because a per-form read under the wrong form is a
        # silent wrong answer; this one has NO CALLERS, so it can't give one.
        # Kept rather than deleted because more of this file has to learn about
        # forms as analysis moves past lc, and this is one of the places that
        # will need it. Clean it up — convert or delete — with that pass, not
        # piecemeal now.
        return {ps:{profile:{check:{v for k,v
                                    in {i for j in [
                                    sense.getcvverificationkeys('lc')[1].items()
                                for sense in self.sensesbyps_profile[ps][profile]
                                                    ]
                                    for i in j
                                        }
                                    if k == check
                                    if v
                                    }
                            for check in {i for j in [
                                 sense.getcvverificationkeys('lc')[1].keys()
                            for sense in self.sensesbyps_profile[ps][profile]
                                                    ]
                                        for i in j
                                            }
                            }
                    for profile in self.ps_profiles[ps]
                    # if profile
                    }
                for ps in self.ps_profiles
                }
    def slicebyerror(self):
        # ONE PASS. This built the key set, then rescanned every sense once
        # PER KEY to collect the ids for it — so `imgselectiondir` and
        # `collectionglosses` were evaluated len(keys)×len(senses) times, and
        # both are properties that do work. It is the `dict_by` shape again
        # (the rescan-instead-of-grouping item), and it costs nothing when
        # every sense has an image directory and everything when none does,
        # which is exactly the situation it exists to report on.
        #   Same keys, same ids, same order: the group lists come out in
        # sense order either way.
        errors={}
        for i in self.senses:
            if i.imgselectiondir:
                continue
            # word_list_n, not `cawln`: the attribute was renamed and this
            # line was not, so ANY sense without an image directory raised
            # AttributeError while loading the database — the project could
            # not open (a user's screen, 2026-10-14).
            errors.setdefault((i.word_list_n,
                               ', '.join(i.collectionglosses or [])),
                              []).append(i.id)
        keys=set(errors)
        # log.info("Errors ({}): {}".format(len(errors),errors))
        if keys:
            log.info("keys ({}): {}".format(len(keys),list(keys)[:min(len(keys)-1,5)]))
        for cawl,glosses in list(errors)[:min(len(errors),5)]:
            log.error("Neither CAWL line nor English glosses point "
                "to a real directory, so I can't tell which image "
                "directory to use for these senses. "
                "\nFurthermore, I don't have both the line and glosses, "
                "so I can't construct a directory name to write to: "
                "{}-{} ({}): {}"
                "".format(cawl,glosses,len(errors[(cawl,glosses)]),
                errors[(cawl,glosses)][:min(len(errors[(cawl,glosses)]),5)]))
    def _group_entries_by(self, textof, keepnone=False):
        """{lang: {text: [entries with that text]}} in ONE PASS per language.

        These three were the `dict_by` shape, and the most expensive instance
        of it left after the 1.15.23 sweep (the rescan-instead-of-grouping
        item). Written out, the old form was:

            {l:{t:[j for j in self.entries if t == j.lx.textvaluebylang(l)]
                for t in [i.lx.textvaluebylang(l) for i in self.entries]
                if t}
             for l in self.analangs}

        The key list is one entry per ENTRY, not per distinct text — so for a
        lexicon of n entries it rescans all n entries n times, calling
        `textvaluebylang` on each: n² calls, ~2.9 million on Kent's 1700-entry
        Demo. `slicebylc` carried a hand-written "#1.14s" at its call site
        (:148) and sat inside the 4.2-second gap that the boot profile puts
        before `legacylangconvert` (2026-09-14).

        THE RESULT IS IDENTICAL, not merely equivalent: a dict comprehension
        keyed on repeated values keeps the FIRST occurrence's position, which
        is entry order, and `setdefault` inserts on first occurrence too; the
        grouped lists are in entry order either way, duplicates included.

        `keepnone` because `slicebypl` did NOT filter empty keys and the
        other two did — preserved rather than tidied, since a caller may be
        reading `entriesbypl[l][None]`.
        """
        out={}
        for l in self.analangs:
            bylang={}
            for i in self.entries:
                t=textof(i,l)
                if t or keepnone:
                    bylang.setdefault(t,[]).append(i)
            out[l]=bylang
        return out
    def slicebylx(self):
        #This can be converted to by profile in main.py
        self.entriesbylx=self._group_entries_by(
                            lambda i,l: i.lx.textvaluebylang(l))
    def slicebylc(self):
        #This can be converted to by profile in main.py
        self.entriesbylc=self._group_entries_by(
                            lambda i,l: i.lc.textvaluebylang(l))
    def slicebypl(self):
        """Is this used? if so, 'Plural' here should be generalized."""
        #This can be converted to by profile in main.py
        self.entriesbypl=self._group_entries_by(
                            lambda i,l: i.fieldvalue('Plural',l),
                            keepnone=True)
    def slicebyimp(self):
        """Is this used? if so, .imp should be updated."""
        raise
        #This can be converted to by profile in main.py
        self.entriesbyimp={l:{i.imp.textvaluebylang(l):i}
                            for i in self.entries
                            if hasattr(i,'imp')
                            for l in self.analangs
                            if l in i.imp.forms
                        }
    def slicebyftype(self):
        self.entriesbyftype={f:{l:{i.fields[f].textvaluebylang(lang=l):i}}
                            for i in self.entries
                            for f in i.fields
                            for l in self.analangs
                            if l in i.fields[f].forms
                            }
        self.sensesbyftype={f:{l:{t:[i for i in self.senses
                                    if f in i.fields
                                    if t == i.fields[f].textvaluebylang(l)
                                    ]
                                }}
                            for i in self.senses
                            for f in i.fields
                            for l in self.analangs
                            if l in i.fields[f].forms
                            for t in [i.fields[f].textvaluebylang(l)]
                            }
        # log.info("senses: {}".format(self.senses))
        # log.info("nsenses: {}".format(len(self.senses)))
    def getentrynode(self,**kwargs):
        if not kwargs:
            return self.entries #these are class Entry
        else:
            return self.get('entry',**kwargs).get() #these are not
    def getsensenode(self,**kwargs):
        # log.info("senseid: {}".format(senseid))
        x=self.get('sense',**kwargs,
                    # showurl=True
                    ).get()
        # log.info("x: {}".format(x))
        if x:
            return x[0]
    def addmodexamplefields(self,**kwargs):
        """WRONG: framed now contains a dictionary for analang, to store different
        forms for lx, lc, pl and imp. So we need to find that (only) by
        framed.framed[analang][ftype] glosses are still by
        framed.framed[analang], as those fields are not typically glossed
        independently
        """
        log.info(_("Adding values (in lift.py) : {}").format(kwargs))
        #These should always be there:
        senseid=kwargs.get('senseid')
        location=kwargs.get('location')
        fieldtype=kwargs.get('fieldtype','tone') # needed? ever not 'tone'?
        oldtonevalue=kwargs.get('oldfieldvalue',None)
        showurl=kwargs.get('showurl',False)
        # ftype=kwargs.get('ftype')
        if not oldtonevalue:
            exfieldvalue=self.get("example/tonefield/form/text",
                                senseid=senseid,
                                location=location,
                                showurl=showurl
                                ).get('node')
        else:
            exfieldvalue=self.get("example/tonefield/form/text",
                            senseid=senseid,
                            tonevalue=oldtonevalue, #to clear just "NA" values
                            showurl=showurl,
                            location=location
                                ).get('node')
            # Set values for any duplicates, too. Don't leave inconsisted data.
        tonevalue=kwargs.get('fieldvalue') #don't test for this above
        analang=kwargs.get('analang')
        write=kwargs.get('write',False)
        framed=kwargs.get('framed',None)
        if framed:
            forms=framed.framed #because this should always be framed, with correct form
            glosslangs=framed.glosslangs
        if exfieldvalue:
            for e in exfieldvalue:
                e.text=tonevalue
            # If we modify the tone value, check for form and gloss conformity:
            if framed: #if it's specified, that is...
                formvaluenode=self.get("example/form/text", senseid=senseid,
                    analang=analang, location=location, showurl=True).get('node')
                if formvaluenode:
                    formvaluenode=formvaluenode[0]
                    if forms[analang] != formvaluenode.text:
                        log.debug("Form changed! ({}≠{})".format(
                                                        forms[analang],
                                                        formvaluenode.text))
                        formvaluenode.text=forms[analang]
                elif analang in forms:
                    log.error("Found example with tone value field, but no form "
                            "field? ({}-{}); adding".format(senseid,location))
                    example=self.get("example", senseid=senseid,
                        location=location, showurl=True).get('node')
                    Node.makeformnode(example[0],analang,forms[analang])
                glossesnode=self.get("example/translation",
                                    senseid=senseid,
                                    location=location,
                                    showurl=showurl
                                    ).get('node')
                #If the glosslang data isn't all provided, ignore it.
                for lang in [g for g in glosslangs if g in forms and forms[g]]:
                    glossvaluenode=self.get("form/text",
                                node=glossesnode[0], senseid=senseid,
                                glosslang=lang,
                                location=location,
                                showurl=showurl
                                ).get('node')
                    log.debug("glossvaluenode: {}".format(glossvaluenode))
                    if glossvaluenode:
                        glossvaluenode=glossvaluenode[0]
                        if forms[lang] != glossvaluenode.text:
                            log.debug("Gloss changed! ({}≠{})".format(forms[lang],
                                                            glossvaluenode.text))
                            glossvaluenode.text=forms[lang]
                    elif lang in forms:
                        log.debug("Gloss missing for lang {}; adding".format(lang))
                        Node.makeformnode(glossesnode[0],lang,forms[lang])
        elif not framed:
            log.error("No node found, nor form info provided! {}-{}"
                        "".format(senseid,location))
        else: #If not already there, make it.
            log.info("Didn't find that example already there, creating it...")
            sensenode=self.getsensenode(senseid=senseid)
            if sensenode is None:
                log.info("Sorry, this didn't return a node: {}".format(senseid))
                return
            attrib={'source': 'AZT sort on {}'.format(getnow())}
            p=Node(sensenode, tag='example', attrib=attrib)
            p.makeformnode(analang,forms[analang])
            """Until I have reason to do otherwise, I'm going to assume these
            fields are being filled in in the glosslang language."""
            fieldgloss=Node(p,tag='translation',attrib={'type':'Frame translation'})
            for lang in glosslangs:
                if lang in forms:
                    fieldgloss.makeformnode(lang,forms[lang])
            exfieldvalue=p.makefieldnode(fieldtype,glosslangs[0],text=tonevalue,
                                                                gimmetext=True)
            p.makefieldnode('location',glosslangs[0],text=location)
        if write:
            self.write()
        self.updatemoddatetime(senseid=senseid,write=write)
    def forminnode(self,node,value):
        """Returns True if `value` is in *any* text node child of any form child
        of node: [node/'form'/'text' = value] Is this needed?"""
        for f in node.findall('form'):
            for t in f.findall('text'):
                if t.text == value:
                    return True
        return False
    def convertalltodecomposed(self):
        """Do we want/need this? Not using anywhere..."""
        for form in self.nodes.findall('.//form'):
            if form.get('lang') in self.analangs:
                for t in form.findall('.//text'):
                    t.text=rx.makeprecomposed(t.text)
    def findduplicateforms(self):
        """This removes duplicate form nodes in lx or lc nodes, not much point.
        """
        dup=False
        for entry in self.nodes:
            formparents=entry.findall('lexical-unit')+entry.findall('citation')
            for fp in formparents:
                for lang in self.analangs:
                    forms=fp.findall('form[@lang="{}"]'.format(lang))
                    if len(forms) >1:
                        log.info("Found multiple form fields in an entry: {}"
                                "".format([x.find('text').text for x in forms]))
                        dup=True
        if not dup:
            log.info("No duplicate form fields were found in the lexicon.")
    def findduplicateexamples(self):
        def noninteger(x):
            try:
                int(x)
            except (ValueError,TypeError):
                return x
        emptytextnode=EmptyTextNodePlaceholder()
        dup=False
        senses=self.nodes.findall('entry/sense')
        for sense in senses:
            t = threading.Thread(target=self.findduplicateexample,
                            args=(sense,noninteger,emptytextnode))
            t.start()
    def findduplicateexample(self,sense,noninteger,emptytextnode):
        senseid=sense.get('id')
        for l in self.locations:
            examples=sense.findall('example/field[@type="location"]/'
                                    'form[text="{}"]/../..'.format(l)) #'senselocations'
            if len(examples)>1:
                log.error("Found multiple/duplicate examples (of the same "
                    "location ({}) in the same sense ({}): {})"
                "".format(l,senseid,[
                    x.findall('form[@lang="{}"]/text'.format(lang)).text
                        for x in examples
                        for lang in self.analangs
                        if len(x.find('form[@lang="{}"]/text'.format(lang)))]))
                """Before implementing the following, we need a test for
                presence of audio file link, and different tone values,
                including which to preserve if different (i.e., not '')"""
                # for e in examples[1:]:
                #     sense.remove(e)
                dup=True
                nodes={}
                uniq={}
                first={}
                langs=self.analangs+self.glosslangs
                for n in self.analangs:
                    nodes['al-'+n]=[]
                for n in self.glosslangs:
                    nodes['gl-'+n]=[]
                for n in ['value']:
                    nodes[n]=[]
                for example in examples:
                    for lang in self.analangs:
                        # log.info("looking for {} (analang) data".format(lang))
                        l=example.findall("form[@lang='{}']/text"
                                            "".format(lang))
                        """I actually don't want data from alternate analangs.
                        A→Z+T should be producing examples with exactly
                        one analang (at least for now), so if I find one
                        here, that should be good."""
                        # if not l:
                        #     log.info("empty node found for {}".format(lang))
                        #     l=[emptytextnode] #must distinguish empty/missing nodes
                        nodes['al-'+lang].extend(l)
                    for lang in self.glosslangs:
                        # log.info("looking for {} (glosslang) data".format(lang))
                        g=example.findall("translation/form[@lang='{}']"
                                        "/text".format(lang))
                        if not g:
                            # log.info("No text node found for {}".format(lang))
                            g=[emptytextnode]
                        for gi in g:
                            # if gi.text and ('‘' in gi.text or '’' in gi.text):
                                gi.text=rx.stripquotes(gi.text)
                        nodes['gl-'+lang].extend(g)
                    #This should ultimately have [@lang='{}'].analang
                    t=example.findall("field[@type='tone']/form/text")
                    if not t:
                        log.info("empty tone node found")
                        t=[emptytextnode]
                    nodes['value'].extend(t)
                for n in nodes:
                    """Collect all distinct values, not considering
                    missing nodes (None) or values that differ only by
                    initial or final quotes. Notably, i.text as None is
                    allowed, as this is an important difference to track"""
                    uniq[n]=list(set([rx.stripquotes(textornone(i))
                                        for i in nodes[n]
                                        if i is not None]))
                if [n for n in uniq if len(uniq[n]) >1]: #any multiples
                    # if not [l for l in langs if len(uniq[l]) >1]: #nonlang
                    if not [l for l in uniq if len(uniq[l]) >1
                                                if l != 'value']: #nonlang
                        nonint=[noninteger(j) for j in uniq['value'] #nonint
                                            if noninteger(j) is not None]
                        nonnone=[j for j in uniq['value'] #nonint
                                            if j is not None]
                        if not nonint or len(nonint) >1:
                            if nonnone and len(nonnone) == 1:
                                """This is where we save an integer tone
                                value, and ditch a None value."""
                                log.info("A single non-None value found: {}"
                                        "".format(nonnone[0]))
                                savevalue=nonnone[0]
                            else:
                                log.info("Sorry, I don't know how to combine "
                                    "these example values: {} ({}) "
                                    "(senseid: {})"
                                    "".format(uniq[n],n,senseid))
                                continue
                        else: #only one noninteger tone value
                            savevalue=nonint[0]
                            log.info("A single non-integer value found: {}"
                                    "".format(nonint[0]))
                        log.info("These examples have the same "
                                    "language data, so we will merge their "
                                    "tone values, if possible. ({})"
                                    "".format(uniq))
                        for example in examples:
                            #This should ultimately have [@lang='{}'].analang
                            l=[i.text for i in example.findall(
                                                'form[@lang="{}"]/text'
                                                ''.format(self.analangs[0]))
                                    if i]
                            url=("field[@type='tone']/form[text='{}']"
                                "".format(savevalue))
                            if not example.find(url):
                                et=example.find(
                                    "field[@type='tone']/form/text"
                                    )
                                if not et:
                                    et=emptytextnode
                                log.info("Removing duplicate ({}) "
                                "example with value: {}"
                                "".format(l, et.text))
                                sense.remove(example)
                            else:
                                log.info("Keeping duplicate ({}) "
                                "example with value: {}".format(l,
                                    savevalue))
                    else:
                        log.info("It looks like we are dealing with "
                            "different language data in the examples, so "
                            "you  will need to resolve this manually: {}"
                            "".format(uniq))
                else:
                    log.info("It looks like all examples have all the same "
                        "values, so we're deleting all but the first: {}"
                        "".format(uniq))
                    for example in examples[1:]:
                        sense.remove(example)
        #     self.write()
        # else:
        # if not dup:
        #     log.info("No duplicate examples (same sense and location) were "
        #             "found in the lexicon.")
    def addtoneUF(self,senseid,group,analang,guid=None,**kwargs):
        showurl=kwargs.get('showurl',False)
        write=kwargs.get('write',True)
        node=self.get('sense',senseid=senseid,showurl=showurl).get()
        if node == []:
            log.info("Sorry, this didn't return a node: guid {}; senseid {}"
                                        "".format(guid,senseid))
            return
        t=self.get('field/form/text',node=node[0],ftype='tone',
                    showurl=showurl
                    ).get()
        if t == []:
            # log.info("No sense level tone field found, making")
            p=Node(node[0],tag='field',attrib={'type':'tone'})
            p.makeformnode(analang,text=group)
        else:
            # log.info("Sense level tone field found ({}), using".format(
            #                                                         t[0].text
            #                                                         ))
            t[0].text=group
        # t=self.get('field/form/text',node=node[0],ftype='tone',
        #             showurl=True
        #             ).get()
        # log.info("Sense level tone field now '{}'.".format(t[0].text))
        # prettyprint(node[0])
        self.updatemoddatetime(guid=guid,senseid=senseid,write=write)
        """<field type="tone">
        <form lang="en"><text>toneinfo for sense.</text></form>
        </field>"""
    def addmediafields(self, node, url, lang,**kwargs):
        """This fuction will add an XML node to the lift tree, like a new
        example field."""
        """The program should know before calling this, that there isn't
        already the relevant node --since it is agnostic of what is already
        there."""
        showurl=kwargs.get('showurl',False)
        write=kwargs.get('write',True)
        # log.info("Adding {} value to {} location".format(url,node))
        possibles=node.findall("form[@lang='{lang}']/text".format(lang=lang))
        for possible in possibles:
            # log.info("Checking possible: {} (index: {})".format(possible,
            #                                         possibles.index(possible)))
            if hasattr(possible,'text'):
                if possible.text == url:
                    # log.info("This one is already here; not adding.")
                    return
        form=Node(node,tag='form',attrib={'lang':lang})
        t=form.maketextnode(text=url)
        # prettyprint(node)
        """Can't really do this without knowing what entry or sense I'm in..."""
        if write:
            self.write()
    def addmodcitationfields(self,entry,langform,lang):
        citation=entry.find('citation')
        if citation is None:
            citation=Node(entry, tag='citation')
            citation.makeformnode(lang=lang,text=langform)
    def addpronunciationfields(self,**kwargs):
        """This fuction will add an XML node to the lift tree, like a new
        pronunciation field."""
        """The program should know before calling this, that there isn't
        already the relevant node."""
        guid=kwargs.get('guid',None)
        senseid=kwargs.get('senseid',None)
        if guid is not None:
            node=self.get('entry',guid=guid,showurl=True).get()[0]
        elif senseid is not None:
            node=self.get('entry',senseid=senseid,showurl=True).get()[0]
        analang=kwargs.get('analang')
        glosslangs=kwargs.get('glosslangs')
        forms=kwargs.get('framed').forms
        fieldtype=kwargs.get('fieldtype','tone')
        fieldvalue=kwargs.get('fieldvalue')
        location=kwargs.get('location')
        p=Node(node, tag='pronunciation')
        p.makeformnode(lang=analang,text=forms[analang])
        p.makefieldnode(type=fieldtype,lang=glosslangs[0],text=fieldvalue)
        for lang in glosslangs:
            p.makefieldnode(type='gloss',lang=lang,text=forms[lang])
        p.maketraitnode(type='location',value=location)
        if senseid is not None:
            self.updatemoddatetime(senseid=senseid)
        elif guid is not None:
            self.updatemoddatetime(guid=guid)
        self.write()
        """End here:""" #build up, or down?
        """<pronunciation>
            <form lang="gnd"><text>dìve</text></form>
            <field type="tone">
                <form lang="gnd"><text>LM</text></form>
            </field>
            <trait name="location" value="Isolation"/>
        </pronunciation>
        <pronunciation>
            <form lang="gnd"><text>Languageform here</text></form>
            <field type="tone"><form lang="en"><text>HL representation</text></form></field>
            <field type="gloss"><form lang="fr"><text>Gloss here</text></form></field>
            <trait name="location" value="With Other Stuff" />
        </pronunciation>
        """
    def updatemoddatetime(self,guid=None,senseid=None,write=True):
        """This updates the fieldvalue, ignorant of current value."""
        if senseid is not None:
            surl=self.get('sense',senseid=senseid) #url object
            for s in surl.get():
                s.attrib['dateModified']=getnow() #node
            eurl=self.get('entry',senseid=senseid) #url object
            for e in eurl.get():
                e.attrib['dateModified']=getnow() #node
        elif guid is not None: #only if no senseid given
            for e in self.get('entry',guid=guid).get():
                e.attrib['dateModified']=getnow()
        if write:
            self.write()
    def _log_parse_failure(self,e):
        """Say WHY and WHERE a LIFT wouldn't parse, and WHICH BYTES we read.

        Two possibilities have to be told apart, and until now nothing let us
        (Kent 2026-08-26: a `git checkout HEAD -- <lift>` restored the file and it
        STILL failed to load):
          a. the committed file is itself corrupt — corruption reached history;
          b. the file is fine on disk and something mangles it during load.
        The size + sha256 below decide it: compare them against the committed
        blob (`git show HEAD:<file> | sha256sum`, `| wc -c`). Same digest means
        the committed bytes really are bad — case (a). Different means something
        rewrote the file after checkout — case (b), and the mtime says when."""
        fn=str(self.filename)
        log.error("LIFT PARSE FAILED: %s", fn)
        log.error("LIFT PARSE FAILED: %s: %s", type(e).__name__, e)
        try:
            import hashlib
            st=os.stat(fn)
            h=hashlib.sha256()
            with open(fn,'rb') as f:
                for chunk in iter(lambda: f.read(1<<20), b''):
                    h.update(chunk)
            log.error("LIFT PARSE FAILED: %d bytes, mtime %s, sha256 %s "
                    "(compare: `git show HEAD:%s | sha256sum`)",
                    st.st_size,
                    time.strftime('%Y-%m-%d %H:%M:%S',
                                time.localtime(st.st_mtime)),
                    h.hexdigest(), pathlib.Path(fn).name)
        except Exception as ex:
            log.error("LIFT PARSE FAILED: couldn’t stat/hash it: %s", ex)
        # ElementTree's ParseError carries (line, column); show that line and its
        # neighbours, which is usually the whole diagnosis.
        pos=getattr(e,'position',None)
        try:
            with open(fn,'r',encoding='utf-8',errors='replace') as f:
                lines=f.readlines()
            log.error("LIFT PARSE FAILED: %d lines", len(lines))
            if pos:
                ln,col=pos
                log.error("LIFT PARSE FAILED: at line %s, column %s", ln, col)
                for i in range(max(0,ln-3), min(len(lines), ln+2)):
                    log.error("LIFT PARSE FAILED: %s%5d| %.300s",
                            '>>' if i==ln-1 else '  ', i+1,
                            lines[i].rstrip('\n'))
            # The tail regardless: truncation is the failure we have in hand, and
            # it shows there rather than at the reported position.
            log.error("LIFT PARSE FAILED: last 200 chars: %r",
                        ''.join(lines[-3:])[-200:] if lines else '')
        except Exception as ex:
            log.error("LIFT PARSE FAILED: couldn’t read it as text: %s", ex)
        self._log_committed_version(fn)
    def _log_committed_version(self,fn):
        """The COMMITTED bytes beside the on-disk ones, so the two cases separate
        themselves in the log instead of by hand (Kent 2026-08-26).

        Same digest as the file above ⇒ the corruption is IN HISTORY, and a
        checkout can only restore it — which is exactly what he saw. A committed
        tail that ends properly while the disk one doesn't ⇒ the file was fine
        when committed and something broke it since.

        `HEAD:./<name>` resolves relative to `-C <dir>`, so this needs no
        repo-relative path. Bounded and best-effort: a lexicon that isn't in a
        repo, or a git that isn't there, is a normal answer, not an error."""
        try:
            import subprocess, hashlib
            p=pathlib.Path(fn)
            r=subprocess.run(['git','-C',str(p.parent),'show',
                            'HEAD:./{}'.format(p.name)],
                            capture_output=True,timeout=30)
            if r.returncode:
                log.error("LIFT PARSE FAILED: no committed copy to compare "
                        "(git said: %.200s)",
                        (r.stderr or b'').decode('utf-8','replace').strip())
                return
            blob=r.stdout
            log.error("LIFT PARSE FAILED: committed HEAD copy is %d bytes, "
                    "sha256 %s", len(blob),
                    hashlib.sha256(blob).hexdigest())
            tail=blob.decode('utf-8','replace').splitlines()[-5:]
            log.error("LIFT PARSE FAILED: committed HEAD copy, last 5 lines:")
            for l in tail:
                log.error("LIFT PARSE FAILED: HEAD| %.300s", l)
            if b'</lift>' not in blob[-512:]:
                log.error("LIFT PARSE FAILED: the COMMITTED copy is ALSO cut "
                        "off — the corruption is in history, so a checkout "
                        "cannot fix it.")
        except Exception as ex:
            log.error("LIFT PARSE FAILED: couldn’t read the committed copy: %s",
                        ex)
    MAX_REPAIRS=200 # a parse reports ONE error at a time; bound the loop
    # An attribute value that swallowed stray quotes. Anchored so the mess must be
    # the LAST attribute on the line and every attribute BEFORE it well-formed
    # ([\w:-]+="[^"]*"), which is exactly the shape a Python repr produces:
    #     <trait name="Noun-infl-class" value="(('ngom','li'),('ngombi',"'"))" />
    # The greedy middle then runs to the last quote before `/>`. Refusing the
    # general case is deliberate: on a line with several damaged attributes, a
    # greedy grab would happily produce something that PARSES but means something
    # else, which is worse than failing to load.
    _BAD_ATTR=re.compile(r'^(\s*<[\w:-]+(?:\s+[\w:-]+="[^"]*")*\s+[\w:-]+=")'
                        r'(.*)'
                        r'("\s*/?>\s*)$')
    def _repair_unparseable(self,e):
        """Repair known malformations IN PLACE, verify by re-parsing, and keep the
        original. Returns True only if the file now parses.

        Rolling back to a committed revision was the plan for corruption — but for
        this class repair is strictly better: a rollback discards whatever the
        user has done since, while escaping a quote discards nothing. And it is
        the only thing that helps when the bad bytes are ALSO the committed ones.

        Only ever touches a file that has ALREADY failed to parse, always writes
        `<name>.unparseable-<stamp>` first, and reverts if the repair doesn't
        actually fix it — so the worst case is the file we started with."""
        try:
            with open(str(self.filename),'r',encoding='utf-8') as f:
                lines=f.readlines()
        except Exception as ex:
            log.error("LIFT REPAIR: can’t read the file to repair it: %s",ex)
            return False
        fixed=[]
        for _n in range(self.MAX_REPAIRS):
            pos=getattr(e,'position',None)
            if not pos:
                break #nothing to aim at
            ln=pos[0]
            if not 0<ln<=len(lines):
                break
            m=self._BAD_ATTR.match(lines[ln-1])
            if not m or '"' not in m.group(2):
                break #not a shape we know how to fix; don't guess
            head,val,tail=m.groups()
            # Escape BARE ampersands only — one already part of an entity
            # (&amp; &#39; &#x27;) must be left alone, or a valid value gets
            # double-escaped into nonsense while we are "repairing" it.
            val=re.sub(r'&(?![a-zA-Z][a-zA-Z0-9]*;|#[0-9]+;|#x[0-9a-fA-F]+;)',
                        '&amp;',val)
            lines[ln-1]=head+val.replace('"','&quot;')+tail
            fixed.append(ln)
            try:
                from xml.etree import ElementTree as _ET
                _ET.fromstring(''.join(lines))
                break #parses now
            except Exception as e2:
                e=e2 #next error; keep going
        else:
            log.error("LIFT REPAIR: gave up after %d repairs",self.MAX_REPAIRS)
            return False
        if not fixed:
            return False
        # Verify BEFORE writing anything: a repair that doesn't parse is not a
        # repair, and we must not leave the user worse off than we found them.
        try:
            from xml.etree import ElementTree as _ET
            _ET.fromstring(''.join(lines))
        except Exception as ex:
            log.error("LIFT REPAIR: repaired %d line(s) and it STILL doesn’t "
                    "parse (%s); leaving the file alone",len(fixed),ex)
            return False
        keep='{}.unparseable-{}'.format(self.filename,
                    time.strftime('%Y%m%d-%H%M%S'))
        try:
            import shutil
            shutil.copy2(str(self.filename),keep)
            with open(str(self.filename),'w',encoding='utf-8') as f:
                f.writelines(lines)
        except Exception as ex:
            log.error("LIFT REPAIR: couldn’t write the repair: %s",ex)
            return False
        msg=_("Your lexicon wouldn’t open: {n} attribute value(s) contained "
            "quotes that hadn’t been escaped (line(s) {lines}). A-Z+T has "
            "repaired them and kept the original at {keep}. Nothing was "
            "lost.").format(n=len(fixed),
                        lines=', '.join(str(i) for i in fixed),keep=keep)
        log.warning("LIFT REPAIR: fixed line(s) %s; original kept at %s",
                    fixed,keep)
        try:
            NotifyUser(msg,title=_("Lexicon repaired"))
        except Exception as ex:
            log.info("couldn’t report the repair: %s",ex)
        return True
    CATASTROPHIC_SHRINK=4 # refuse a save under 1/Nth of what it replaces
    def _written_file_sane(self,tmp,filename):
        """(ok, why) — cheap sanity on the file we just wrote, BEFORE it replaces
        the user's data or goes to the daemon.

        A production machine is holding a LIFT that ends about five entries in,
        mid-`<field>` (Kent 2026-08-26). Whatever produced it, the lesson is that
        a writer returning without raising does NOT mean the bytes are good — so
        check before committing to them. Without this gate a truncated file is not
        merely a local loss: on a collab project it gets committed and pushed, and
        one machine's bad write reaches the whole team.

        Three cheap checks first, because they fail fast and name the problem
        plainly:
          - empty/missing;
          - doesn't end in the closing tag — i.e. TRUNCATED;
          - collapsed to a fraction of the file it would replace. Same shape as
            azt-collab's `_looks_catastrophic_output`, which exists because a
            merge there once went 1700 entries to 1 field.

        Then a FULL PARSE. An earlier version of this stopped at the cheap three,
        reasoning that parsing a multi-MB LIFT roughly doubles the local cost of
        a save (~0.07s indent + ~0.21s serialise). The evidence overruled it: the
        second corruption found (Kent 2026-08-26) was a `<trait>` whose value
        carried an unescaped `"`, from a Python tuple repr —

            value="(('ngom', 'li'), ('ngombi', "'"))"

        — a file that is complete, correctly terminated, and full-sized, and NOT
        well-formed. The cheap checks pass it; only a parse catches it. Since the
        thing being protected is the entire lexicon, and the alternative is
        shipping malformed XML to the user's disk and (on a collab project) to
        their teammates, the parse is worth its cost."""
        try:
            n=os.path.getsize(tmp)
        except OSError as e:
            return False,_("it isn’t there ({e})").format(e=e)
        if not n:
            return False,_("it is empty")
        try:
            with open(tmp,'rb') as f:
                f.seek(max(0,n-512))
                tail=f.read()
        except OSError as e:
            return False,_("it can’t be read back ({e})").format(e=e)
        if b'</lift>' not in tail:
            return False,_("it is cut off — no closing tag at the end")
        try:
            old=os.path.getsize(filename)
        except OSError:
            old=0 #first write, or replacing nothing: nothing to compare against
        if old and n*self.CATASTROPHIC_SHRINK<old:
            return False,_("it is {n} bytes, replacing {old} — a collapse, not "
                    "an edit").format(n=n,old=old)
        # The real gate: does it PARSE? Everything above is a fast reject.
        try:
            from xml.etree import ElementTree as _ET
            _t0=time.perf_counter()
            _ET.parse(tmp)
            _el=time.perf_counter()-_t0
            if _el>0.5:
                log.info("save validation parsed %d bytes in %.2fs",n,_el)
        except Exception as e:
            # Say WHERE, exactly as the load-side failure does — the position is
            # most of the diagnosis, and here we still have the good file.
            _pos=getattr(e,'position',None)
            _at=_(" at line {ln}, column {col}").format(ln=_pos[0],col=_pos[1]
                        ) if _pos else ''
            return False,_("it isn’t valid XML{at}: {e}").format(at=_at,e=e)
        return True,''
    def read(self):
        """this parses the lift file into an entire ElementTree tree,
        for reading or writing the LIFT file."""
        self.tree,self.nodes=et.readxml(self.filename)
        self.nodes=Lift(self,self.nodes)
        # self.tree=et.parse(self.filename)
        # self.nodes=self.tree.getroot()
        log.info("Done reading LIFT file.")
        """This returns the root node of an ElementTree tree (the entire
        tree as nodes), to edit the XML."""
    def stamp_dates_now(self):
        """Set every dateCreated/dateModified in the file to now. For a
        template (CAWL): its entries are new to the project made or filled
        from it, and kept the template's 2008/2011 dates, which make them look
        older than everything a project has done (Kent 2026-11-11). Returns
        the number of nodes stamped."""
        now=getnow()
        n=0
        for node in self.nodes.iter():
            stamped=False
            for attr in ('dateCreated','dateModified'):
                if attr in node.attrib:
                    node.attrib[attr]=now
                    stamped=True
            n+=stamped
        return n
    def regenerate_ids(self):
        """New guids for every entry and sense, for a template (CAWL): each
        project made or filled from it got the template's, so every CAWL
        project shared them (Kent 2026-11-11: "just stamp real GUIDs"). An id
        ending in '_<guid>' ('???_…', 'body_…') keeps its prefix; any other id
        becomes the new guid. The template has no relations (nothing refers to
        these ids), and CAWL entries are found by their SILCAWL number, not
        by guid. Returns the number of nodes given new ones."""
        import uuid
        guidrx=re.compile('_?[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$')
        n=0
        for node in self.nodes.iter():
            if node.tag not in ('entry','sense'):
                continue
            new=str(uuid.uuid4())
            if 'guid' in node.attrib:
                node.attrib['guid']=new
            old=node.get('id')
            if old is not None:
                m=guidrx.search(old)
                node.attrib['id']=(old[:m.start()]+'_'+new
                                    if m and m.start() else new)
            n+=1
        return n
    def writegzip(self,dir=None,filename=None):
        import gzip
        if filename is None:
            filename=self.filename
        compressed=filename+'_'+getnow()+'.gz'
        if dir != None:
             compressed=os.path.join(dir,compressed)
        data=self.write()
        with open(filename,'r') as d:
            data=d.read()
            with gzip.open(compressed, "wt") as f:
                f.write(data)
                f.close()
                d.close()
        return compressed
    def writelzma(self,filename=None):
        try:
            import lzma
        except ImportError:
            from backports import lzma
        """This writes changes back to XML."""
        """When this goes into production, change this:"""
        #self.tree.write(self.filename, encoding="UTF-8")
        if filename is None:
            filename=self.filename
        compressed=filename+'_'+getnow()+'.7z'
        data=self.write()
        with open(filename,'r') as d:
            data=d.read()
            # with lzma.LZMAFile(compressed,'w') as t:
            with lzma.open(compressed, "wt") as f:
                f.write(data)
                f.close()
                # t.write(d)
                # t.close()
                d.close()
        return compressed
    def writebackup(self):
        self.write(self.backupfilename)
    def _log_save_cost(self,nbytes,t_indent,t_ser,t_submit,outcome,
                        t_replace=None):
        """One greppable line per save: where the time went, and how big the file
        is. Phase 0 of the azt-collab desktop save-cost item — a one-line edit rewrites
        the whole document, so the split between the full-tree reindent, the
        serialize+write, and the daemon submit is what decides whether per-entry
        submission (Phase 3) is worth a contract change or whether the cost is all
        daemon-side. Grep: 'save cost:'.

        Deliberately not gated on a debug flag: it is one line per save, and the
        machine that needs measuring is a field machine we can't attach to."""
        try:
            total=t_indent+t_ser+t_submit+(t_replace or 0.0)
            log.info("save cost: %.1f MB | indent %.2fs + serialize %.2fs + "
                    "submit %.2fs + replace %s = %.2fs (thread) | outcome %s",
                    (nbytes/1048576.0) if nbytes and nbytes>0 else -1,
                    t_indent,t_ser,t_submit,
                    '—' if t_replace is None else '%.2fs'%t_replace,
                    total,outcome)
        except Exception as e: # a measurement must never break a save
            log.info("save cost line failed: %s", e)
    def write(self,filename=None):
        """This writes changes back to XML."""
        if filename is None:
            filename=self.filename
        # log.info(f"{filename=} ({type(filename)=})")
        write=0
        nodes=self.nodes
        # SAVE-COST INSTRUMENTATION (2026-07-30, the azt-collab desktop save-cost item,
        # Phase 0). A one-line edit rewrites the WHOLE file — easily 16 MB — so
        # before changing anything we need the split: how much is the full-tree
        # reindent, how much the serialize+write, how much the daemon submit. These
        # are the numbers that say whether per-entry submission (Phase 3) is worth
        # a contract change, or whether the cost is all daemon-side.
        _t_start=time.perf_counter()
        xmlfns.indent(self.nodes)
        _t_indent=time.perf_counter()-_t_start
        tree=et.ElementTree(self.nodes)
        _t_ser=0.0
        try:
            tmp=str(filename)+'.part'
            if file.exists(tmp):
                file.remove(tmp)
            # log.info(f"{tmp=} ({type(tmp)=})")
            _t0=time.perf_counter()
            tree.write(tmp, encoding="UTF-8")
            # FSYNC BEFORE THE RENAME. os.replace below gives ATOMICITY — the
            # destination is never half-written by us — but NOT DURABILITY: the
            # rename can reach the disk while the new file's data is still in the
            # page cache, so a crash or power loss leaves the right filename with
            # a missing tail. That is not theoretical: a production machine is
            # holding a LIFT that ends about five entries in, mid-<field> node
            # (Kent 2026-08-26). ext4's default data=ordered mostly hides this;
            # Windows, network shares and cloud-synced folders do not.
            #   Cost is one flush of a file we just wrote, on a path that already
            # takes ~0.2s to serialise — and the thing it protects is the whole
            # lexicon.
            #   FSYNC FAILURE FAILS THE SAVE. It used to warn and carry on, which
            # was worse than doing nothing: if fsync fails with ENOSPC the tail
            # may never have reached the disk, but the validation below reads the
            # file back THROUGH THE PAGE CACHE, sees it complete, and cheerfully
            # replaces the user's good lexicon with one that is short after the
            # next reboot. That is the exact failure this is here to prevent, and
            # it is Kent's own precondition: no commit after a write unless the
            # write completed (2026-08-26).
            with open(tmp,'rb+') as _f:
                _f.flush()
                os.fsync(_f.fileno())
            _t_ser=time.perf_counter()-_t0
            write=True
        except Exception as e:
            error=_("There was a problem writing to partial file: "
                "{tmp} ({e})").format(tmp=tmp,e=e)
            log.error(error)
        if write:
            _ok,_why=self._written_file_sane(tmp,filename)
            if not _ok:
                # Keep the bad bytes under a name the NEXT save won't reuse: the
                # top of this method removes `<name>.part` before writing, so
                # leaving it there would destroy the only copy of whatever went
                # wrong — and possibly the only copy of the user's edits.
                _kept=tmp
                try:
                    _kept='{}.corrupt-{}'.format(tmp,
                                time.strftime('%Y%m%d-%H%M%S'))
                    os.replace(tmp,_kept)
                except Exception as e:
                    log.error("could not set aside the bad %s: %s",tmp,e)
                    _kept=tmp
                error=_("Refusing to save {name}: the file just written looks "
                    "corrupt ({why}). Your previous file has NOT been touched, "
                    "so nothing already saved is lost — but THIS SESSION’S "
                    "CHANGES ARE NOT SAVED. The bad file is kept at {kept} in "
                    "case it can be recovered.").format(
                        name=pathlib.Path(filename).name,why=_why,kept=_kept)
                log.error("REFUSING SAVE: %s (%s); bad file kept at %s",
                            filename,_why,_kept)
                # The user MUST hear this: a silent refusal leaves them believing
                # their work is saved, which is worse than the corruption.
                try:
                    NotifyUser(error,title=_("Save refused"))
                except Exception as e:
                    log.error("could not report the refused save: %s",e)
                write=False
        if write:
            # Collab seam (see backend/core/collab.py): when this db
            # belongs to a daemon-connected project, the .part handoff
            # + commit happen server-side (base-aware, so a merge that
            # landed since our last save is folded in instead of
            # clobbered). Only the LIVE file goes through the daemon —
            # backups/templates (explicit filename arg) stay direct.
            # 'fallback' means the daemon didn't take it (unavailable);
            # the legacy replace below then runs unchanged.
            try:
                _bytes=os.path.getsize(tmp)
            except OSError:
                _bytes=-1
            submit=getattr(self,'collab_submit',None)
            collab_fallback=False
            _t_submit=0.0
            # DISTINGUISH THE TWO NON-DAEMON REASONS (2026-07-30). This used to read
            # '(no daemon)' for both, which is actively misleading in the save-cost
            # log: it made three measured saves look like "the daemon was down" when
            # the daemon was up and simply wasn't asked. Note a daemon that IS asked
            # and fails logs 'fallback', never this — so neither label below ever
            # means "the server broke".
            #   not-attached  → this Lift has no collab_submit (project not attached)
            #   other-file    → a backup/template write, which by design never goes
            #                   through the daemon (writebackup → self.filename
            #                   differs). Such a save is NOT the hot path and its
            #                   timings must not be read as one.
            if submit is None:
                outcome='(collab not attached)'
            elif str(filename) != str(self.filename):
                outcome='(backup/other file — not the hot path)'
            else:
                outcome='(no daemon)' #unreachable; kept so outcome is always set
            if submit is not None and str(filename) == str(self.filename):
                _t0=time.perf_counter()
                try:
                    outcome=submit(filename,tmp)
                except Exception as e:
                    log.error(f"collab submit raised; falling back to "
                                f"direct write: {e}")
                    outcome='fallback'
                _t_submit=time.perf_counter()-_t0
                if outcome == 'ok':
                    # Log BEFORE this early return, or every successful collab
                    # save — the common case — goes unmeasured. No replace on this
                    # path: the daemon consumed the staged file.
                    self._log_save_cost(_bytes,_t_indent,_t_ser,_t_submit,outcome)
                    self.write_OK=True
                    self.write_error=None
                    return
                collab_fallback=True
            _t_replace=0.0
            try:
                _t0=time.perf_counter()
                os.replace(tmp,filename)
                # And fsync the DIRECTORY, so the rename itself survives a crash:
                # the file's data is already durable (above), but the directory
                # entry pointing at it need not be. POSIX only — Windows can't
                # open a directory, so this is best-effort by design.
                try:
                    _dfd=os.open(str(pathlib.Path(filename).parent),os.O_RDONLY)
                    try:
                        os.fsync(_dfd)
                    finally:
                        os.close(_dfd)
                except Exception as e:
                    log.info("directory fsync skipped for %s: %s",filename,e)
                _t_replace=time.perf_counter()-_t0
                # Logged AFTER the replace (2026-07-30): the first field numbers
                # showed 5-6 s between this line and "Done writing to lift", so the
                # measured section clearly wasn't the whole cost. The replace is the
                # only azt work left in the thread, so timing it separates disk time
                # from the completion-poll latency on the main thread.
                self._log_save_cost(_bytes,_t_indent,_t_ser,_t_submit,outcome,
                                    t_replace=_t_replace)
                self.write_OK=True
                self.write_error=None
                if collab_fallback:
                    # The daemon didn't take this save, so it can't
                    # re-anchor the session's LIFT snapshot either
                    # (§ 8b obligation 6). Without this, our own bytes
                    # read as team changes once the daemon returns and
                    # commits them.
                    record=getattr(self,'collab_record_stat',None)
                    if record is not None:
                        try:
                            record()
                        except Exception as e:
                            log.error(f"collab stat re-anchor: {e}")
                return
            except OSError:
                error=_("There was a problem writing "
                    "{name} file to {parent} "
                    "directory. This is what’s here: "
                    "{listing}").format(name=pathlib.Path(filename).name,
                        parent=pathlib.Path(filename).parent,
                        listing=os.listdir(pathlib.Path(filename).parent))
                log.error(error)
        self.write_OK=False
        self.write_error=error
    def strip_lxlc_forms(self):
        for n in (self.nodes.findall('entry/lexical-unit')+
                    self.nodes.findall('entry/citation')):
            for f in n.findall('form'):
                n.remove(f)
        log.info("Stripped lexical-unit and citation forms from LIFT file.")
    def get_langs(self,analang=None):
        """These are ordered by frequency in the database"""
        log.info(f"get_langs: analang={analang}")
        if lo:=self.collect_and_sort_plausible_lang_codes():
            log.info(_("Invalid codes found in data: {langs}").format(langs=lo))
        if err:=self.find_plausible_analang(analang):
            raise ValueError(err)
        if err:=self.find_plausible_otherlangs():
            raise ValueError(err) #This should never happen; reconsider?
    def collect_and_sort_plausible_lang_codes(self):    
        #collect every example of every lc, lx, and ph language form in the database
        langs=[i.get('lang') for i in self.nodes.findall('entry/citation/form'
                                    )+self.nodes.findall('entry/lexical-unit/form'
                                    )+self.nodes.findall('entry/pronunciation/form')]
        #order by frequency
        l_ordered=[i[0] for i in collections.Counter(langs).most_common()] #tups
        # log.info(f"Found these languages in lc/lx/ph fields: {l_ordered} ({len(langs)})")
        for l in ['audiolangs','tonelangs','phoneticlangs']:
            #pull out those with the code for this language type
            setattr(self,l,[i for i in l_ordered if self.language_codes[l] in i
                                                and self.language_codes['machine'] not in i])
            #remove those taken
            l_ordered=[i for i in l_ordered if i not in getattr(self,l)] 
        #pull out the rest that are valid and not a machine language
        self.analangs=[i for i in l_ordered if langtags.tag_is_valid(i)
                                            and self.language_codes['machine'] not in i]
        #remove those taken
        return [i for i in l_ordered if i not in self.analangs] 
    def recorded_analang_candidates(self):
        """Base language codes recovered from the audio/tone/phonetic form langs
        by stripping their type code (e.g. 'nml-Zxxx-x-audio' -> 'nml'). The
        language you RECORD/transcribe in IS the object language, so this
        recovers the analang for a recordings-only import whose text forms are
        only LWC glosses (en/fr/pt). Valid tags only, order preserved."""
        out=[]
        for langtype in ['audiolangs','tonelangs','phoneticlangs']:
            code=self.language_codes[langtype]
            for i in getattr(self,langtype,[]):
                base=i.replace(code,'') if code else i
                if base and langtags.tag_is_valid(base) and base not in out:
                    out.append(base)
        return out
    def find_plausible_analang(self,analang=None):
        """Privileges, in order:
        1. analang from settings (needed in a multilingual dictionary)
        2. filename base, if it matches a language in the data (text OR recorded)
        3. the language of the RECORDINGS/transcriptions — the object language,
           recovered from audio/tone/phonetic langs; beats text-form langs, which
           are often just LWC glosses (en/fr/pt)
        4. any text-form language (self.analangs)
        5. filename base, if a valid tag
        """
        for glang in {'fr','en'} & set(self.analangs):
            log.info(f"Examples of LWC lang {glang} found; is this correct?")
        # set up a code to try from the filename
        tryname=file.getfilenamebase(self.filename)
        recorded=self.recorded_analang_candidates()
        # self.analangs have already passed langtags.tag_is_valid
        if analang: # explicit setting wins
            log.info(_("Using analang={analang} from settings.").format(analang=analang))
            self.analang=analang
        elif tryname in self.analangs or tryname in recorded:
            log.info(_("Found file name base in the data’s languages; assuming "
                    "that and moving on. To select another analysis language for "
                    "this database, change it in the settings."))
            self.analang=tryname
        elif recorded:
            log.info(_("Using ‘{a}’ — the language of the recordings/transcriptions "
                    "— as the analysis language (the text forms look like LWC "
                    "glosses). Change it in settings if this is wrong."
                    ).format(a=recorded[0]))
            self.analang=recorded[0]
        elif self.analangs:
            self.analang=self.analangs[0] #if multilingual, pick the most common if not in settings
        elif langtags.tag_is_valid(tryname): #since not limited to self.analangs anymore
            log.info(_("No valid language-encoded data yet: extrapolating analysis "
                    "language from file name ({tryname}).").format(tryname=tryname))
            self.analang=tryname
        else:
            self.analang=None #don't require hasattr
            return _("I can’t find a plausible analang! {analangs} {filename} {tryname}"
                        ).format(analangs=self.analangs,filename=self.filename,tryname=tryname)
    def find_plausible_otherlangs(self):
        """for possible audio, phonetic and tone language scripts:
        1. build from analang (should_be), if that or none was found in data
        2. take another lang of this type if it contains self.analang 
        3. otherwise, leave as None for now.
        """
        if not self.analang:
            return _("No analang found; can’t find other langs.")
        for langtype in ['audiolang','tonelang','phoneticlang']:
            langtypepl=langtype+'s'
            should_be=self.analang+self.language_codes[langtypepl]
            ls=getattr(self,langtypepl)
            alls=[i for i in ls if self.analang in i]
            if ls and should_be not in ls and alls: 
                # ls has at least one entry with analang, but not should_be:
                setattr(self,langtype,alls[0])
            else: # if not ls, or should_be in ls, or ls has entries, but none with analang:
                setattr(self,langtype,should_be)
    def getglosslangs(self):
        """These are ordered by frequency in the database"""
        g=self.get('gloss').get('lang')
        d=self.get('definition/form').get('lang')
        self.glosslangs=[i[0] for i in collections.Counter(g+d).most_common()]
        log.info(_("gloss languages found: {langs}").format(langs=self.glosslangs))
        # A lexicon with no glosses at all (words cut from a text) is fine;
        # annotations still need a language, so use English there.
        self.annotationlang=self.glosslangs[0] if self.glosslangs else 'en'
        log.info(_("Using first gloss language for new annotations: {lang}").format(lang=self.annotationlang))
    def getfieldnames(self,guid=None,lang=None): # all field types in a given entry
        self.fieldnames={l:set([k
                                    for i in self.entries
                                    for k in i.fields
                                    if l in i.fields[k].forms
                                    ])
                                for l in self.analangs+self.glosslangs
                                if [k for i in self.entries #no set()
                                    for k in i.fields
                                    if l in i.fields[k].forms
                                    ]
                                }
        log.info('Fields found in Entries: {}'.format(self.fieldnames))
    def getsensefieldnames(self,guid=None,lang=None): # all field types in a given entry
        """Which field names carry data in which language, across all senses.

        ONE PASS. It used to be a dict comprehension whose OUTER loops ran
        over every (sense, field, language) TRIPLE — thousands of them — and
        rebuilt the inner set by scanning all senses and all their fields for
        each one. Every triple sharing a language recomputed the identical
        set and overwrote it, and the whole thing produced five keys.

        Measured on Kent's log, 2026-09-14: **32.6 seconds** of a 53-second
        boot, between this method's line and `getfieldnames`' — for 1700
        senses, ~19ms each. The LIFT XML parse that precedes it takes 0.1s.
        `getfieldnames` just above has the right shape by accident: its outer
        loop is the ~11 languages, not the data.

        FAITHFUL, including one oddity worth keeping: the old outer loop did
        not test `if k`, so a language appearing only under an unnamed field
        still got a key, with an empty set. `setdefault` below preserves
        that rather than quietly changing what callers see.
        """
        names={}
        for sense in self.senses:
            fields=sense.fields     # bound once: `fields` is a property on
                                    # Sense, so `sense.fields[k]` in the
                                    # inner loop re-ran it per field
            for k,field in fields.items():
                for l in field.forms:
                    names.setdefault(l,set())
                    if k:
                        names[l].add(k)
        self.sensefieldnames=names
        log.info('Fields found in Senses: {}'.format(self.sensefieldnames))
    def getlocations(self,guid=None,lang=None): # all field locations in a given entry
        self.locations=list(dict.fromkeys(self.get('example/locationfield/form/text',
                                                    what='text',
                                                    # showurl=True
                                                    ).get('text')))
        log.info('Locations found in Examples: {}'.format(self.locations))
    def getsenseidsbyps(self,ps=None):
        if ps:
            d=self.get('sense',ps=ps).get('senseid')
            try:
                self.senseidsbyps[ps]=d
            except AttributeError:
                self.senseidsbyps={ps:d}
            nd=len(self.senseidsbyps[ps])
            try:
                self.nsenseidsbyps[ps]=nd
            except AttributeError:
                self.nsenseidsbyps={ps:nd}
            log.info("Found {} senses with lexical category {}".format(
                                                    self.nsenseidsbyps[ps],ps))
        else:
            # start=time.time()
            self.senseidsbyps={ps:self.get('sense',ps=ps).get('senseid')
                                for ps in self.pss}
            self.nsenseidsbyps={ps:len(self.senseidsbyps[ps])
                                for ps in self.senseidsbyps}
            # print(time.time()-start)
    def getsenseids(self):
        self.senseids=[i.id for i in self.senses]
        self.nsenseids=len(self.senseids)
    def getentrieswanalangdata(self):
        #do each of these, then cull
        self.getentrieswlexemedata() #sets: self.(n)entrieswlexemedata
        self.getentrieswcitationdata() #sets: self.(n)entrieswcitationdata
        for lang in self.analangs.copy():
            if (not self.nentrieswlexemedata[lang] and
                not self.nentrieswcitationdata[lang]):
                self.analangs.remove(lang)
            elif not (self.nentrieswlexemedata[lang] > self.nguids/100 or
                        self.nentrieswcitationdata[lang] > self.nguids/100
                    ):
                log.info("Analysis language ˋ{}ˊ appears in in less than "
                        "1% of entries ({}): {} "
                        "".format(lang,
                                    (self.nentrieswcitationdata[lang]+
                                    self.nentrieswlexemedata[lang]),
                                    [i.get('id')
                                    for i in (self.entrieswlexemedata[lang]+
                                            self.entrieswcitationdata[lang])
                                    ],
                                ))
    def getentrieswcitationdata(self):
        self.entrieswcitationdata={lang:[
                                    i for j in self.entriesbylc[lang].values()
                                    for i in j
                                        ]
                                    for lang in self.analangs
                                    }
        self.nentrieswcitationdata={lang:len(self.entrieswcitationdata[lang])
                                    for lang in self.entrieswcitationdata
                                    }
    def getentrieswlexemedata(self):
        self.entrieswlexemedata={lang:[
                                    i for j in self.entriesbylx[lang].values()
                                    for i in j
                                        ]
                                    for lang in self.analangs
                                    }
        self.nentrieswlexemedata={lang:len(self.entrieswlexemedata[lang])
                                    for lang in self.entrieswlexemedata
                                    }
    def getfieldswsoundfiles(self):
        """This is NOT sensitive to sense level fields, which is where we store
        analysis and verification. This should just pick up entry form fields,
        or CAWL numbers, etc, which shouldn't be coded for analang."""
        self.fieldswannotations={}
        self.fieldswsoundfiles={}
        self.nfieldswsoundfiles={}
        self.nfieldswannotations={}
        self.fields={}
        self.nfields={}
        # for l in self.fieldnames:
        #     del self.fieldnames[l] #for testing cases without fields!
        # sense/example: frame examples only (they have a location field), not
        # a text word's phrase (Sense.getphrase)
        fieldopts={'sense/example':'sense/example[field]'}
        fieldopts.update({k:k for k in ['citation',
                                'lexical-unit']})
        fieldopts.update(
                            {f:'field[@type="{}"]'.format(f)
                                    for l in self.analangs
                                    if l in self.fieldnames
                                    for f in self.fieldnames[l]
                                    })
        # log.info("fieldopts: {}".format(fieldopts))
        for lang in self.analangs:
            self.fields[lang]={}
            self.fieldswannotations[lang]={}
            # fieldswsoundfiles[lang]={}
            self.nfields[lang]={}
            # self.nfieldswsoundfiles[lang]={}
            self.nfieldswannotations[lang]={}
            for field in fieldopts:
                self.fields[lang][field]=[i for i in
                    self.nodes.findall('entry/{}/form[@lang="{}"]/text'
                                        ''.format(fieldopts[field],lang))
                                        if i.text
                                        ]
                self.nfields[lang][field]=len(self.fields[lang][field])
                self.fieldswannotations[lang][field]=[i for i in
                    self.nodes.findall('entry/{}/form[@lang="{}"]/annotation'
                                        ''.format(fieldopts[field],lang))
                                        if i.get('value')
                                                ]
                self.nfieldswannotations[lang][field]=len(
                                        self.fieldswannotations[lang][field])
        #get actual audiolangs here; relate to analangs elsewhere
        for lang in self.audiolangs:
            self.fieldswsoundfiles[lang]={}
            self.nfieldswsoundfiles[lang]={}
            for field in fieldopts:
                self.fieldswsoundfiles[lang][field]=[i for i in
                    self.nodes.findall('entry/{}/form[@lang="{}"]/text'
                                        ''.format(fieldopts[field],lang))
                                        if i.text
                                                ]
                self.nfieldswsoundfiles[lang][field]=len(self.fieldswsoundfiles
                                                                [lang][field])
                log.info("Found {} fieldswsoundfiles for {}/{}".format(
                            self.nfieldswsoundfiles[lang][field],field,lang))
        # log.info("Found {} fieldswsoundfiles".format(self.nfieldswsoundfiles))
    def report_counts(self):
        # log.info(f"{self.nentrieswcitationdata=}")# in nfields
        # log.info(f"{self.nentrieswlexemedata=}")# in nfields
        if self.analang not in self.nfields:
            log.info(f"{self.analang=} not found in {self.nfields=}")
            return
        counts=self.nfields[self.analang]
        fields=['citation', 'lexical-unit', 'Plural', 'Imperative']
        l=[f"{field}:\t{counts[field]}" for field in fields 
                        if field in counts]
        acounts=self.nfieldswsoundfiles[self.audiolang]
        afields=['citation', 'lexical-unit', 'Plural', 'Imperative']
        l+=[f"audio in {field}:\t{acounts[field]}" for field in afields 
                        if field in acounts]
        log.info("\n".join(l))
        ps_profile_counts={ps:{profile:len(self.sensesbyps_profile[ps][profile])
                                    for profile in self.sensesbyps_profile[ps]
                                } 
                                    for ps in self.sensesbyps_profile 
                                    }
        for ps in [i for i in ps_profile_counts if i in ['Noun','Verb']]:
            l=['\n'.join([ps+':','\n'.join([
                '\t'.join([profile+':',str(ps_profile_counts[ps][profile])]) 
                for profile in ps_profile_counts[ps]
                if profile
                                            ])
                        ]) 
               ]
            # log.info("\n".join(l))
        # log.info(f"{self.nfields=} \n"
        #         f"{counts['Plural']+counts.get('Imperative',0)==counts['lexical-unit']=} \n"
        #         f"{ps_profile_counts=}")
        return counts,ps_profile_counts
        # log.info(f"{self.nfieldswannotations=}")
    def get_segments_annotated(self):
        d_all=dict()
        for sense in self.senses:
            for ftype in sense.ftypes:
                for lang in sense.ftypes[ftype].forms:
                    d=sense.ftypes[ftype].annotationvaluedictbylang(lang)
                    for k in d:
                        try:
                            d_all[k].add(d[k])
                        except KeyError:
                            d_all[k]={d[k]}
        return d_all
    def getsenseswglosslangdata(self):
        #do each of these, then cull in the second one
        self.getsenseswglossdata() #sets: self.nentrieswglossdata
        self.getsenseswdefndata() #sets: self.nentrieswdefndata
        for lang in self.glosslangs.copy():
            if not self.nsenseswdefndata[lang] and (
                                    not self.nsenseswglossdata[lang]):
                self.glosslangs.remove(lang) #do this just once
    def getsenseswglossdata(self):
        senseswglossdata={lang:[
                                i for i in self.senses
                                if i.glossvaluesbylang(lang)
                                ]
                                for lang in self.glosslangs
                            }
        self.nsenseswglossdata={lang:len(senseswglossdata[lang])
                                    for lang in senseswglossdata
                                }
        for lang in [l for l in self.nsenseswglossdata if
                        0 < self.nsenseswglossdata[l] < self.nguids/100]:
                log.info("Glosslang ˋ{}ˊ appears in less than "
                        "1% ({}) of sense glosses: {}"
                        "".format(lang,self.nsenseswglossdata[lang],
                                [i.get('id') for i in senseswglossdata[lang]]
                                    ))
    def getsenseswdefndata(self):
        senseswdefndata={lang: [i for i in self.senses
                                # for lang in self.glosslangs
                                if i.definition.textvaluebylang(lang)
                                ]
                        for lang in self.glosslangs}
        self.nsenseswdefndata={lang:len(senseswdefndata[lang])
                                for lang in senseswdefndata}
        for lang in [l for l in self.nsenseswdefndata if
                        0 < self.nsenseswdefndata[l] < self.nguids/100]:
                log.info("Glosslang ˋ{}ˊ appears in less than "
                        "1% ({}) of sense definitions: {}"
                        "".format(lang,self.nsenseswdefndata[lang],
                                    [i.get('id') for i in senseswdefndata[lang]]
                                    ))
    def getguids(self):
        self.guids=self.get('entry').get('guid')
        self.nguids=len(self.guids)
    def fillentryAwB(self,a,b):
        """This is for filling in a database with SIL CAWL info; it doesn't
        treat lexeme or citation, etc. info, just sense/gloss, CAWL, and
        semantic domain fields."""
        """Nothing (yet?) fancy for testing for each having a node, nor
        combining them; only moves if A node is absent or empty."""
        asense=a.find('sense')
        agloss={}
        """Start by getting info from node A to match against"""
        for n in [i for i in asense if i.tag == 'gloss']:
            lang=n.get('lang')
            agloss[lang]=n.find('text')
            if agloss[lang]:
                agloss[lang]=agloss[lang].text
        """For now, these two are either there or not."""
        asilcawl=asense.find("field[@type='SILCAWL']")
        if isinstance(asilcawl,et.Element):
            asilcawlt=asilcawl.find('form/text').text
        else:
            asilcawlt=EmptyTextNodePlaceholder()
        asdn=asense.find("trait[@name='semantic-domain-ddp4']")
        if isinstance(asdn,et.Element):
            asd=asdn.get('value')
        else:
            asd=None
        """Then test if node B has the more info, and if so, add to A"""
        bsense=b.find('sense')
        for n in [i for i in bsense if i.tag == 'gloss']:
            lang=n.get('lang')
            if n.find('text') and (lang not in agloss or not agloss[lang]):
                asense.append(n) #append the node wholesale, not values.
        bsilcawl=bsense.find("field[@type='SILCAWL']")
        bsilcawlt=bsilcawl.find('form/text').text
        if isinstance(bsilcawl,et.Element): #Should always be, but just to be sure
            if not asilcawlt or bsilcawlt != asilcawlt:
                asense.append(bsilcawl) #copy over if empty or not the same
            #     log.info("yes,")
            # try:
            #     log.info("bsilcawl copied over to asense?: {}/{}".format(
            #     asilcawl.find('form/text').text,
            #     bsilcawl.find('form/text').text
            #     ))
            # except:
            #     log.info("bsilcawl copied over to asense?: {}/{}".format(
            #     asilcawl,
            #     bsilcawl.find('form/text').text
            #     ))
        bsdn=bsense.find("trait[@name='semantic-domain-ddp4']")
        bsd=bsdn.get('value')
        if bsd: #Should always be, but just to be sure
            if not asd or bsd != asd:
                asense.append(bsdn) #copy over if empty or not the same
            #     try:
            #         log.info("bsdn copied over to asense: {}/{}".format(
            #         asdn.get('value'),
            #         bsdn.get('value')
            #         ))
            #     except:
            #         log.info("bsdn copied over to asense: {}/{}".format(
            #         asdn,
            #         bsdn.get('value')
            #         ))
            # else:
            #     log.info("bsdn not copied over to asense: {}/{}".format(
            #     asdn.get('value'),
            #     bsdn.get('value')
            #     ))
    """Set up"""
    def nc(self):
        nounclasses="1 2 3 4 5 6 7 8 9 10 11 12 13 14"
    def clist(self): #This variable gives lists, to iterate over.
        log.log(2,"Creating CV lists from scratch")
        """These are all possible forms, that I have ever run across.
        If I find something new (or you tell me!) we can add it here.
        Forms not actually in the data get removed below."""
        """Note, objects will be found in the order listed, so put the
        larger/longer objects first, if you ever want to find them ('ts' must
        precede 't', or you will only find t+s=CC, not ts=C)"""
        """This is a dictionary of theoretically possible segment graphs,
        by category and number of glyphs, with consonant dictionaries nested
        inside it, by category."""
        # Don't include any profile-legit characters in these variables, or they
        # will get picked up again during the analysis
        c={}
        c['pvd']={}
        c['pvd'][2]=['bh','dh','gh','gb',
                    'bb','dd','gg', 'gu', #French
                    # 'gw','dw', 'ɗw', #gnd
                    'mb','nd','ŋg',
                    'Mb', 'Bw', #tsh
                    ]
        c['pvd'][3]=[
                    # 'ndw', 'ŋgw' #gnd
                    ]
        c['pvd'][1]=['b','B','d','g','ɡ', #,'G' messes with profiles
                    'ག', #/ɡa/
                    'ད', #/da/
                    'བ', #/ba/
                    ]
        c['p']={}
        c['p'][2]=['kk','kp','cc','pp','pt','tt','ck',
                    'qu', #French
                    'mp', 'nt', 'nk', 'ŋk',
                    # 'kw','tw',
                    'Pk','Pw', #tsh
                    'pʰ','tʰ','kʰ','qʰ',
                    'p̚', 't\u031A','k\u031A','q\u031A',#IPA
                    ] #gnd
        c['p'][1]=['p','P','ɓ','Ɓ','t','ɗ','ɖ','c','k','q',
                    'ç', #French
                    'ཀ', #/ka/
                    'ཁ', #/kʰa/
                    'ཏ', #/ta/
                    'ཐ', #/tʰa/
                    'པ', #/pa/
                    'ཕ', #/pʰa/
                    ]
        c['fvd']={}
        c['fvd'][2]=['bh','vh','zh',
                    # 'zw' #gnd
                    ]
        c['fvd'][1]=['j','J','v','z','Z','ʒ','ð','ɣ','ʑ',
                    'ཇ', #/dʒa/
                    'ཛ', #/dza/
                    ] #problems w x?
        c['f']={}
        c['f'][3]=['sch']
        c['f'][2]=['ch','ph','sh','hh','pf','bv','ff','sc','ss','th',
                    # 'hw','sw' #gnd
                    ]
        #Assuming x is voiceless, per IPA and most useage...
        c['f'][1]=['F','f','s','ʃ','θ','x','h', #not 'S'
                    'ɦ','χ','ʂ','ɕ','ʁ','ʑ','ʐ', #IPA
                    'ཞ','ཞ', #/ʒa/
                    'ཟ', #/za/
                    'ར', #/ra/
                    'ལ', #/la/
                    'ཧ', #/ha/
                    'འ', #/ɦa/
                    'ཤ', #/ʃa/
                    'ས', #/sa/
                    'ཡ', #/ja/ #This and the next are here because these are
                    'ཝ', #/wa/ #clearly consonants, in this syllabic form
                ]
        c['avd']={}
        c['avd'][2]=['dj','dz','dʒ','dʐ','dʑ']
        c['avd'][3]=['n'+i for i in c['avd'][2]]
        # c['avd'][3]=['ndz','ndʐ','ndʑ'
        #             # 'dzw' #gnd
        #             ]
        # c['avd'][4]=['ndzw'] #gnd
        c['a']={}
        c['a'][1]=['ཅ', #/tʃa/
                    'ཆ', #/tʃʰa/
                    'ཙ', #/tsa/
                    'ཚ', #/tsʰa/
                    ]
        c['a'][2]=['ts','tʃ','tʂ','tɕ']
        c['a'][3]=['chk','tch']
        c['a'][3].extend([i+'ʰ' for i in c['a'][2]])
        c['a'][3].extend(['n'+i for i in c['a'][2]])
        c['lfvd']={}
        # c['lfvd'][3]=['zlw']
        c['lfvd'][2]=['zl']
        c['lfvd'][1]=['ɮ']
        c['lf']={}
        # c['lf'][3]=['slw']
        c['lf'][2]=['sl']
        c['lf'][1]=['ɬ']
        c['pn']={}
        """If these appear, they should always be single consonants."""
        c['pn'][2]=['ᵐb','ᵐp','ᵐv','ᵐf','ⁿd','ⁿt','ᵑg','ⁿg','ᵑg','ⁿk','ᵑk',
                    'ⁿj','ⁿs','ⁿz',
                ]
        self.hypotheticals=x={} #dict to put all hypothetical segements in, by category
        c['G']={1:['ẅ','y','Y','w','W']}
        c['N']={1:['m','M','n','ŋ','ɲ','ɱ','ɳ',#'N', messed with profiles
                    'ང', #/ŋa/
                    'ན', #/na/
                    'མ', #/ma/
                    'ཉ', #/ɲa/
                    ]}
        c['N'][2]=['mm','ŋŋ','ny','gn','nn']
        c['N'][3]=["ng'"]
        """Non-Nasal/Glide Sonorants"""
        c['S']={1:['l','r']}
        c['S'][2]=['rh','wh','ll','rr',
                    # 'rw','lw' #gnd
                    ]
        for stype in c:
            if stype in ['ʔ','G','N','S']: #'V'?
                consvar=stype
            elif 'vd' in stype:
                consvar='D'
            else:
                consvar='C'
            for nglyphs in [i for i in range(5) if i in c[stype]]:
                for glyph in [i for i in c[stype][nglyphs]
                                if not set(['w','ʷ'])&set(i)
                                ]:
                    try:
                        c[stype][nglyphs+1]+=[glyph+'w']
                    except KeyError:
                        c[stype][nglyphs+1]=[glyph+'w']
            for nglyphs,varsfx in [(4,'qg'),(3,'tg'),(2,'dg'),(1,'')]:
                if c[stype].get(nglyphs):
                    try:
                        x[consvar+varsfx]+=c[stype][nglyphs]
                    except KeyError:
                        x[consvar+varsfx]=c[stype][nglyphs]
        x['ʔ']=['ʔ',
                "ꞌ", #Latin Small Letter Saltillo
                "'", #Tag Apostrophe
                'ʼ'  #modifier letter apostrophe
                ]
        x['V']=[
                #decomposed first:
                #tilde (decomposed):
                'ã', 'ẽ', 'ɛ̃', 'ə̃', 'ɪ̃', 'ĩ', 'õ', 'ɔ̃', 'ũ', 'ʊ̃',
                #Combining Greek Perispomeni (decomposed):
                'a͂', 'i͂', 'o͂', 'u͂',
                #single code point vowels:
                'a', 'e', 'i', 'ə', 'o', 'u',
                'A', 'E', 'I', 'Ə', 'O', 'U',
                'ɑ', 'ɛ', 'ɨ', 'ɔ', 'ʉ', 'ɩ',
                'æ', 'ʌ', 'ɪ', 'ï', 'ö', 'ʊ',
                #for those using precomposed letters:
                'à', 'è', 'ì', 'ò', 'ù',
                'À', 'È', 'Ì', 'Ò', 'Ù',
                'á', 'é', 'í', 'ó', 'ú',
                'Á', 'É', 'Í', 'Ó', 'Ú',
                'â', 'ê', 'î', 'ô', 'û',
                'Â', 'Ê', 'Î', 'Ô', 'Û',
                'ã', 'ẽ', 'ĩ', 'õ', 'ũ',
                'œ','ë', #French
                'ɯ', 'ɤ', 'ˠ', 'ø', #IPA
                'ཨ','ཨ', #/a/
                'ི', #/i/
                'ུ', #/u/
                'ེ', #/e/
                'ོ', #/o/
                ]
        x['Vdg']=['ou','ei','ɨʉ','ai', #requested by bfj
                'óu','éi','ɨ́ʉ','ái',
                'òu','èi','ɨ̀ʉ','ài',
                'yi','yu','yɨ','yʉ', #requested by Jane
                'ai','ea','ou','ay', #For English
                'ee','ei','ey','ie',
                'oa','oo','ow','ue',
                'ai','ei','oe','ae', # for French
                'au','ée','ea','oi',
                'eu','ie','ou',
                ]
        x['Vtg']=['aie','eau']

        x["̀"]=["̀","́","̂","̌","̄","̃"
                , "᷉","̋","̄","̏","̌","̂","᷄","᷅","̌","᷆","᷇","᷉" #from IPA keyboard
                ,"̈" #COMBINING DIAERESIS
                ] #"à","á","â","ǎ","ā","ã"[=́̀̌̂̃ #vowel diacritics
        x['ː']=[":","ː"] # vowel length markers
        x['=']=['=','-','།','་'] #affix boundary markers (incl Tibetan)
        x['.']=['་']
        x['<']=['<','&lt;','&gt;','>','›','»','‹','«','',
                # ';','"','.' #pull these; they shouldn't appear in words
                ] #macron here?
        # """We need to address long and idiosyncratic vowel orthographies,
        # especially for Cameroon. This should also include diacritics, together
        # or separately."""
        # """At some point, we may want logic to include only certain
        # elements in c. The first row is in pretty much any language."""
        actuals={}
        log.log(3,'hypotheticals: {}'.format(x))
        self.s={} #wipe out an existing dictionary
        for lang in self.analangs:
            if lang not in self.s:
                self.s[lang]={}
            for stype in x:
                self.s[lang][stype]=rx.inxyz(self,lang,x[stype])
                # log.debug('hypotheticals[{}][{}]: {}'.format(lang,stype,
                #                                     str(x[stype])))
                # log.debug('Actual Segments found [{}][{}]: {}'.format(lang,stype,
                #                                 str(self.s[lang][stype])))
        log.info('Actual Segments found: {}'.format(self.s))
    def slists(self):
        self.segmentsnotinregexes={}
        self.clist()
    """Get stuff"""
    def gloss(self,**kwargs):
        return self.get('gloss/text', **kwargs).get('text')
    def glosses(self,**kwargs):
        output={} # This produces a dictionary, of forms for each language
        for lang in self.glosslangs:
            kwargs['glosslang']=lang
            output[lang]=self.gloss(**kwargs)#.get('text')
        return output
    def definition(self,**kwargs):
        truncate=kwargs.pop('truncate',False)
        forms=self.get('definition/form/text', **kwargs).get('text')
        if truncate:
            forms=[rx.glossifydefn(f) for f in forms]
        return forms
    def definitions(self,**kwargs):
        output={} # This produces a dictionary, of forms for each language
        for lang in self.glosslangs:
            kwargs['glosslang']=lang
            output[lang]=self.definition(**kwargs)
        return output
    def glossordefn(self,**kwargs):
        forms=self.gloss(**kwargs)
        if forms == []:
            log.info("Missing gloss form; looking for definition form.({})"
                    "".format(kwargs))
            kwargs['truncate']=True
            forms=self.definition(**kwargs)
        return forms
    def glossesordefns(self,**kwargs):
        output={} # This produces a dictionary, of forms for each language
        for lang in self.glosslangs:
            kwargs['glosslang']=lang
            output[lang]=self.gloss(**kwargs)
            if output[lang] == []:
                kwargs['truncate']=True
                output[lang]=self.definition(**kwargs)
        return output
    def citationorlexeme(self,**kwargs):
        """This produces a list; specify senseid and analang as you like."""
        output=self.citation(**kwargs)
        if output == []:
            output=self.lexeme(**kwargs)
            log.info("Missing citation form; looking for lexeme form.({})"
                    "".format(kwargs))
        return output
    def citation(self,**kwargs):
        """This produces a list; specify senseid and analang as you like."""
        output=self.get('citation/form/text',**kwargs).get('text')
        return output
    def citationnode(self,**kwargs):
        """This produces a list; specify senseid and analang as you like."""
        output=self.get('citation',**kwargs).get('node')
        return output
    def citations(self,**kwargs):
        output={} # This produces a dictionary, of forms for each language
        for lang in self.analangs:
            kwargs['analang']=lang
            output[lang]=[i for i in self.citation(**kwargs) if i] #.get('text')
        # log.info("Found the following citation forms: {}".format(output))
        return output
    def lexeme(self,**kwargs):
        """This produces a list; specify senseid and analang as you like."""
        output=self.get('lexeme/form/text',**kwargs).get('text')
        return output
    def lexemenode(self,**kwargs):
        """This produces a list; specify senseid and analang as you like."""
        output=self.get('lexeme',**kwargs).get('node')
        return output
    def lexemes(self,**kwargs):
        output={} # This produces a dictionary, of forms for each language.
        for lang in self.analangs:
            kwargs['analang']=lang
            output[lang]=[i for i in self.lexeme(**kwargs) if i]
        # log.info("Found the following lexemes: {}".format(output))
        return output
    def pronunciationnode(self,**kwargs):
        """This produces a list; specify senseid and analang as you like."""
        output=self.get('pronunciation',**kwargs).get('node')
        return output
    def fieldnode(self,**kwargs):
        """This produces a list; specify senseid and analang as you like."""
        if 'node' in kwargs:
            return [kwargs['node']]
        if 'ftype' not in kwargs or not kwargs['ftype']:
            log.error("I don't know what field you want: {}".format(kwargs))
            return []
        elif kwargs['ftype'] == 'lc':
            return self.citationnode(**kwargs)
        elif kwargs['ftype'] == 'lx':
            return self.lexemenode(**kwargs)
        elif kwargs['ftype'] == 'ph':
            return self.pronunciationnode(**kwargs)
        if 'floc' not in kwargs:
            log.error("I don't know where the field should be (floc should be "
                "either 'sense' or 'entry'; assuming 'entry'): {}"
                "".format(kwargs))
            kwargs['floc']='entry'
        if 'annotationname' in kwargs:
            kwargs[kwargs['ftype']+'annotationname']=kwargs.pop('annotationname')
        if 'annotationvalue' in kwargs:
            kwargs[kwargs['ftype']+'annotationvalue']=kwargs.pop('annotationvalue')
        output=self.get(kwargs['floc']+'/field',**kwargs).get('node')
        return output
    def fieldtext(self,**kwargs):
        """This should take @lang to limit forms by lang, not @analang."""
        """Actually, for now, lx and lc take analang, the secondary forms take
        lang. I should fix this, after preparing. I'm ready to make the change
        in LiftURL, but it will impact other things that are currently working
        """
        t=[]
        for kwargs['node'] in self.fieldnode(**kwargs):
            # log.info("Getting text from node {}".format(node))
            t.extend(self.get('text',**kwargs).get('text'))
        return t
    def fieldvalue(self,**kwargs):
        t=[]
        for kwargs['node'] in self.fieldnode(**kwargs):
            t.extend(self.get('annotation',**kwargs).get('value'))
        return t
    def fieldformnode(self,**kwargs):
        t=[]
        for kwargs['node'] in self.fieldnode(**kwargs):
            t.extend(self.get('form',**kwargs).get())
        return t
    def annotatefield(self,**kwargs):
        if not ('name' in kwargs and 'value' in kwargs):
            log.error("To annotate, I need @name and @value.")
            return
        if not 'analang' in kwargs: #for get(form), below
            log.error("Attention! form annotation without @analang specification "
            "will annotate *all* language forms, which is almost certainly not "
            "what you want! continuing anyway...")
        anndict={ #don't let these pass through as is
                'name': kwargs.pop('name'),
                'value': kwargs.pop('value')
                }
        # kwargs['annotationname']=anndict['name'] #look for value in fieldnode()
        # node=kwargs.pop('node') #because base node changes
        # log.info("Looking w/{}".format(kwargs))
        for kwargs['node'] in self.fieldnode(**kwargs): #these take any annotationname
            for form in self.get('form',
                                lang=kwargs['analang'],
                                **kwargs).get('node'):
                # log.info("Looking in form {} w/{}".format(form,kwargs))
                kwargs.pop('node') #avoid duplication conflict, reset on next iteration
                ann=self.get('annotation', node=form,
                            annotationname=anndict['name'], #only use this here
                            **kwargs).get('node') #name!
                # log.info("Found {}".format(ann))
                for a in ann:
                    a.set('value',anndict['value'])
                if not ann:
                    a=Node(form, tag='annotation', **anndict)
    def extrasegments(self):
        for lang in self.analangs:
            self.segmentsnotinregexes[lang]={}
            """This is not a particularly sophisticated test. I should be
            also looking for consonant glyphs that occur between vowels,
            and vice versa. Later."""
            # nonwordforming=re.compile('[() \[\]\|,\-!@#$*?]')
            invalid=['(',')',' ','[',']','|',',','-','!','@','#','$','*','?'
                        ,'\n']
            for form in [x for x in self.lcs[lang]+self.lxs[lang]
                            if x != None]:
                for x in form:
                    if ((x not in invalid) and
                            (x not in [item for sublist in self.s[lang].values()
                                for item in sublist])):
                        try:
                            self.segmentsnotinregexes[lang][x]+=[form]
                        except KeyError:
                            self.segmentsnotinregexes[lang][x]=[form]
                        # log.debug('Missing {} from {} {}'.format(x,lang,form))
            if len(self.segmentsnotinregexes[lang]) > 0:
                log.info("Some symbols do not appear as a unit in "
                    f"your {lang} regex's. This is fine if they exist with "
                    "other symbols exclusively: "
                    f"{self.segmentsnotinregexes[lang]}")
            else:
                print("No problems!")
                log.info(_("Your regular expressions look OK for {lang} (there are "
                    "no segments in your {lang} data that are not in a regex). "
                    "").format(lang=lang))
                log.info("Note, this doesn't say anything about digraphs or "
                    "complex segments which should be counted as a single "
                    "segment.")
                log.info("--those may not be covered by your regexes.")
    def getpss(self):
        self.pss=[i[0] for i in collections.Counter(
                                            [i.psvalue() for i in self.senses]
                                                    ).most_common() if i[0]]
    def ps(self,**kwargs): #get POS values, limited as you like
        if kwargs:
            return self.get('ps',**kwargs).get('value')
        else:
            return collections.Counter([i.psvalue() for i in self.senses])
    def getpssbylang(self,analang=None): #get all POS values in the LIFT file
        ordered={}
        if analang: #if one specified (after not initially found with data)
            analangs=self.analangs+[analang]
        else:
            analangs=self.analangs
        for lang in analangs:
            counted = collections.Counter(self.ps(lang=lang))
            ordered[lang] = [value for value, count in counted.most_common()
                            if value] #don't include '' or None!
        log.info("Found these ps values, by frequency: {}".format(ordered))
        return ordered
    def getmorphtypes(self): #get all morph-type values in the LIFT file
        m=collections.Counter(self.get('morphtype').get('value')).most_common()
        log.info("Found these morph-type values: {}".format(m))
        return m
        """CONTINUE HERE: Making things work for the new lift.get() paradigm."""
    def copylctolx(self,**kwargs): #kwargs was read but never taken
        # This is a copy operation, leaving lc in place
        for e in self.getentrynode(**kwargs):
            log.info("Looking at entry w/guid: {}".format(e.guid))
            log.info("Found {}".format(e.lc.forms))
            for lang in e.lc.forms:
                    # log.info("Copying {} from lang {}".format(lcft.text,lcfl))
                """This finds or creates, by lang:"""
                lx=e.lx.textvaluebylang(lang)
                lc=e.lc.textvaluebylang(lang)
                log.info("Copying citation '{}' to lexeme (was {}) for "
                        "lang {}".format(lc,lx,lang))
                e.lx.textvaluebylang(lang,lc) #overwrite in any case
                    # if not lx.text: #don't overwrite info
                    #     lcft.text='' #don't clear
    def convertlxtolc(self,**kwargs):
        # This is a move operation, removing 'from' when done, unless 'to'
        # is both there and different
        kwargs['fromtag']='lexical-unit'
        kwargs['totag']='citation'
        self.convertxtoy(**kwargs)
    def convert1xto1y(self,entry,lang=None,**kwargs):
        if kwargs['fromtag'] in ['definition','gloss']:
            parent=entry.senses[0] #just take first one, for now
        else: #parent of node to find may be sense or entry
            parent=entry
        # log.info("Found entry parent node {}".format(parent))
        if kwargs['fromtag'] == 'gloss':
            froms=parent.glosses
        if kwargs['fromtag'] == 'definition':
            froms=[parent.definition] #just one
        else:
            froms=parent.findall(kwargs['fromtag']) # I need form node, not text node
        # log.info("Found {} entry {} fields".format(len(froms),
        #                                             kwargs['fromtag']))
        for f in froms:
            log.info("Looking at {} {} of entry w/guid: {}"
                    "".format(getattr(f,'lang',''),f.tag,entry.get("guid")))
            if lang:
                if f.tag in ['definition','gloss'] and f.lang != lang:
                    continue
                elif f.tag in ['definition','gloss']:
                    nodes=[f]
                else:
                    nodes=[i for i in Node.childrenwtext(f)
                                if i.get('lang') == lang]
            else:
                nodes=Node.childrenwtext(f)
            log.info("Found {}".format(nodes))
            for ff in nodes:
                # log.info("Working on {}".format(ff))
                ffl=ff.lang
                try:
                    fft=ff.textvaluebylang(lang)
                except AttributeError:
                    fft=ff.textvalue()
                # log.info("Moving {} {} from lang {}".format(ff.tag,fft,ffl))
                """This finds or creates, by lang:""" #This gives text node
                # For now, assuming everything goes to entry:
                if kwargs['totag'] == 'citation':
                    to=entry.lc
                elif kwargs['totag'] == 'gloss':
                    to=entry.glosses[ffl][0]
                else:
                    log.info("convert1xto1y no totag: {}".format(kwargs['totag']))
                    raise
                try:
                    totext=to.textvaluebylang(lang)
                except AttributeError:
                    totext=to.textvalue()
                log.info("Moving {} {}/{} '{}' to {}/{} (was {}) for lang {}"
                        "".format(entry.get("guid"),kwargs['fromtag'],f.tag,fft,
                                    kwargs['totag'],to.tag,totext,ffl))
                if not totext:#,value
                    if f.tag == 'definition' and to.tag == 'citation':
                        to.textvaluebylang(lang,rx.glossdeftoform(fft))
                        # to.text=rx.glossdeftoform(fft.text)
                    if f.tag == 'gloss' and to.tag == 'citation':
                        to.textvaluebylang(lang,rx.glossdeftoform(fft))
                        # to.text=rx.glossdeftoform(fft.text)
                    else:
                        to.textvaluebylang(lang,fft)
                if (to.textvaluebylang(lang) == fft and not kwargs.get('keep')):
                    try:
                        ff.textvaluebylang(lang,'')
                    except AttributeError:
                        ff.textvalue('')
                if (f.tag in ['definition','gloss'] and
                            to.tag == 'citation'):
                    return # just do one
    def convertxtoy(self,lang=None,**kwargs):
        # convert to Entry
        log.info("kwargs: {}".format(kwargs))
        #don't pass these to getentrynode
        f=kwargs.pop('fromtag')
        t=kwargs.pop('totag')
        k=kwargs.pop('keep',False)
        log.info("kwargs: {}".format(kwargs))
        if 'entries' in kwargs:
            entries=kwargs['entries']
        else:
            entries=self.getentrynode(**kwargs) #if no kwargs, all lift.Entries
        log.info("Looking at {} entries ({})".format(len(entries),entries))
        for e in entries:
            log.info("Looking at entry {} ({})".format(e.get('guid'),lang))
            self.convert1xto1y(e,lang,fromtag=f,totag=t,keep=k)
            # if e.get('guid') == '29febd49-9f74-4f6b-8256-21f81d6ba0f2':
            #     prettyprint(e)
            # exit()
    def convertdefntogloss(self,**kwargs):
        # This is a move operation, removing 'from' when done, unless 'to'
        # is both there and different
        kwargs['fromtag']='definition'
        kwargs['totag']='gloss'
        self.convertxtoy(**kwargs)
    def convertglosstocitation(self,lang,**kwargs):
        # This is a move operation, removing 'from' when done, unless 'to'
        # is both there and different
        #This should only ever happen for one lang at a time, to make a demo db
        for sense in self.senses:
            sense.textvaluebyftypelang('lc',lang,
                                        rx.glossdeftoform(
                                        sense.formattedgloss(lang)[0]  #first item of list
                                                            )
                                        )
    def fill_db_images(self): #iterator!
        log.info("Filling in empty image fields where possible")
        # self.get_imgdir() #in case this isn't up to date
        log.info("Writing to {}".format(self.imgdir))
        # enumerate, NOT .index() — see the yield at the end of this loop.
        total=len(self.senses)
        for n,sense in enumerate(self.senses):
            # log.info("Working on line number {}".format(sense.word_list_n))
            # log.info("Working on sense {}".format(sense.id))
            # log.info("Working with image field {}".format(sense.illustrationvalue()))
            # log.info("Working with image directory {}".format(sense.imgselectiondir))
            # log.info("Image directory present: {}".format(file.exists(sense.imgselectiondir)))
            # log.info("Working with image files {}".format(
            #                                 file.getfilesofdirectory(sense.imgselectiondir)))
            # If lift thinks there's a file there, but there isn't,
            # fill in that, too (gating inside the method):
            sense.backfill_illustration()
            # `self.senses.index(sense)` scanned the whole sense list to find
            # the item the loop had just handed us — n²/2 comparisons over
            # the app's largest collection, spent entirely on saying how far
            # along we were. It was also wrong on duplicates: .index returns
            # the FIRST match, so equal senses reported the same percentage
            # and the bar stalled. (the rescan-instead-of-grouping item;
            # found by tests/manual/rescan_sweep.py.)
            yield n*100/total
class EmptyTextNodePlaceholder(object):
    """Just be able to return self.text when asked."""
    def __init__(self):
        # super(EmptyTextNodePlaceholder, self).__init__()
        self.text = None
class Node(et.Element):
    def makefieldnode(self,type,lang,text=None,gimmetext=False):
        n=Node(self,tag='field',attrib={'type':type})
        nn=n.makeformnode(lang,text,gimmetext=gimmetext)
        if gimmetext:
            return nn
        else:
            return n
    def makeformnode(self,lang,text=None,gimmetext=False):
        n=Form(self,attrib={'lang':lang})
        if text:
            n.textvalue(text)
        if gimmetext:
            return n.textnode
        else:
            return n
    def maketextnode(self,text=None,gimmetext=False):
        n=Text(self)
        if text is not None: # allow '' to clear
            n.text=str(text)
        if gimmetext:
            return n
    def maketraitnode(self,type,value,gimmenode=False):
        """obsolete!"""
        n=Node(self,tag='trait',attrib={'name':type, 'value':str(value)})
        if gimmenode:
            return n
    def childrenwtext(self):
        if self.tag == 'gloss':
            if self.findall('text'):
                return [self]
        else:
            return [i for i in self
                        if i.findall('text') and
                        [j for j in i.findall('text') if j.text]
                    ]
    def checkforsecondchild(self,tag):
        """This is only for non-Multiple, single occurrence fields"""
        if len(self.findall(tag)) > 1:
            log.error("{} node in entry {} has multiple forms for {} tag. "
                    "This is not legal LIFT; please fix this!"
                    "".format(self.tag,self.entry.guid,tag))
    def set(self,key,value):
        """Every attribute UPDATE goes through here, as every creation goes
        through Node.__init__ — the two doors into ElementTree's attrib dict.
        See `_safe_attrib_value` for what a non-string does at serialisation
        time, and why nothing catches it later."""
        return super().set(key,_safe_attrib_value(value,self.tag))
    def tagattrib(self,node,**kwargs):
        if isinstance(node,et.Element):
            tag=node.tag
            kwargs.pop('tag','') #in case this is there, too.
            attrib=node.attrib
            kwargs.pop('attrib','') #in case this is there, too.
        else: #i.e., if making a node from scratch
            try:
                tag=kwargs.pop('tag') #don't pass these twice
                attrib=kwargs.pop('attrib',kwargs) #{})
            except KeyError:
                log.error("When making a node, add tag and attrib (dict) "
                            "to kwargs")
                raise
        # if kwargs:
        #     log.info("These kwargs are not being passed on: {}".format(kwargs))
        return tag,attrib
    def isnode(self):
        return isinstance(self,et.Element) #allow boolean True w/o children
    def __init__(self, parent, node=None, **kwargs):
        self.parent=parent
        tag,attrib=self.tagattrib(node,**kwargs) #this pulls from either
        attrib=_safe_attrib(attrib,tag)
        # log.info("Calling with tag: {}, attrib: {}, kwargs: {}".format(
        #                                                 tag, attrib, kwargs
        #                                                     ))
        super(Node, self).__init__(tag, attrib) # **kwargs gives extra attrs
        if isinstance(node,et.Element): #make sure to get all of it
            for child in node:
                self.append(child)
            for attr in ['text', 'tail']:
                setattr(self,attr,getattr(node,attr))
        elif node:
            log.error("Non-et.Element Node provided ? (parent: {}, {}:{})"
                    "".format(self.parent,type(node),node))
            raise
        if isinstance(parent,et.Element):
            if isinstance(node,et.Element): #put back where it came from
                # log.info("replacing with new node: {}".format(self))
                self.index=[i for i in parent].index(node)
                parent.remove(node)
                parent.insert(self.index,self)
            else:
                # Append WITH whitespace hygiene (2026-07-11): a bare append
                # carries no .tail, gluing the serialization ('</sense>
                # <citation>' became '</sense><citation>') — meaningless diff
                # that inflates every future merge. The new LAST child takes
                # the old last child's tail (the indent that closes the
                # parent); that child gets the parent's child-indent
                # (parent.text). Whitespace-only values only; content never
                # touched.
                def _ws(x):
                    return x if (x and not x.strip()) else None
                prev=parent[-1] if len(parent) else None
                parent.append(self) # add new elements after other children
                if prev is not None and _ws(prev.tail):
                    self.tail=prev.tail
                    prev.tail=_ws(parent.text) or prev.tail
                else:
                    self.tail=_ws(parent.tail) or _ws(parent.text)
            self.db=parent.db #keep this available
        elif isinstance(parent,LiftXML): # root element parent is object
            self.db=parent
        # if self.tag not in ['text','form','gloss']:
        #     log.info(f"Init done for {self.tag} node with {[i for i in self]}")
class Lift(Node):
    def __init__(self, parent, node, **kwargs):
        kwargs['tag']='lift'
        super(Lift, self).__init__(parent, node, **kwargs)
class Text(Node):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='text'
        super(Text, self).__init__(parent, node, **kwargs)
        if self.text:
            self.text=self.text.replace('\n','').strip() #don't allow spaces or newlines on edges, no newlines anywhere
class ValueNode(Node):
    def myvalue(self,value=None):
        if value:
            # Type-checked by Node.set — the ONE place that guards attribute
            # updates, as Node.__init__ guards creation. Don't re-check here:
            # two copies of the rule drift apart.
            self.set(self.valuename,value)
        elif value == '':
            del self.attrib[self.valuename]
        return self.get(self.valuename)
    def __init__(self, parent, node=None, **kwargs):
        self.valuename='value' #default
        super(ValueNode, self).__init__(parent, node, **kwargs)
class Annotation(ValueNode):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='annotation'
        if 'attrib' in kwargs and 'name' not in kwargs['attrib']:
            log.error("No name for this annotation! ({})".format(kwargs))
        super(Annotation, self).__init__(parent, node, **kwargs)
class Trait(ValueNode):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='trait'
        super(Trait, self).__init__(parent, node, **kwargs)
class Ps(ValueNode):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='grammatical-info'
        super(Ps, self).__init__(parent, node, **kwargs)
class Form(Node):
    def gettext(self):
        self.textnode=Text(self,self.find('text'))
    def getannotations(self):
        self.annotations={i.get('name'):Annotation(self,i) for i in self
                                            if i.tag == 'annotation'
                        }
    def annotationvaluedict(self):
        return {name:self.annotationvalue(name)
                for name in self.annotations}
    def annotationkeys(self):
        return list(self.annotations)
    def annotationvalue(self,name,value=None):
        if name in self.annotations:
            return self.annotations[name].myvalue(value)
        elif value:
            self.annotations[name]=Annotation(self,attrib={'name':name,
                                                        'value':value})
        else:
            return None
    def removeannotation(self,name):
        """Remove the annotation `name` from this form entirely — the element,
        not just its value (annotationvalue(name,'') leaves an empty
        <annotation name=…/> behind). True if one was removed. Added for the
        primitive key migration (Kent 2026-12-04: primitives renamed #C→#_,
        C#→_#)."""
        a=self.annotations.pop(name,None)
        if a is None:
            return False
        try:
            self.remove(a) # pull object from XML
        except ValueError:
            pass
        return True
    # --- ASR draft storage (ADR 0002)---------------------------------------
    # The <analang>-x-audio form carries ASR transcription drafts as its own
    # annotations, keyed by ASR repo (provenance):
    #     {repo}       -> postprocessed transcription text
    #     ipa-{repo}   -> IPA transcription
    #     tone-{repo}  -> tone melody
    #     md5          -> fingerprint of the audio file the drafts describe
    # Presence of a {repo} annotation IS the record that that model has run on
    # this file. Both the live record->transcribe path and the bulk batch write
    # through persist_drafts; the selector (stage 3) reads via load_drafts. See
    # docs/adr/0002-asr-drafts-as-audio-form-annotations.md.
    ASR_MD5='md5'
    ASR_IPA_PREFIX='ipa-'
    ASR_TONE_PREFIX='tone-'
    def load_drafts(self):
        """Read stored ASR drafts back off this audio form. Inverse of
        persist_drafts. Returns (transcriptions, ipa, tone, md5) where the first
        three are {repo: text} dicts and md5 is the stored fingerprint (or None).
        A legacy form with no ASR annotations yields three empty dicts + None."""
        if not hasattr(self,'annotations'):
            self.getannotations()
        transcriptions,ipa,tone={},{},{}
        md5=None
        for name in self.annotations:
            value=self.annotationvalue(name)
            if name==self.ASR_MD5:
                md5=value
            elif name.startswith(self.ASR_IPA_PREFIX):
                ipa[name[len(self.ASR_IPA_PREFIX):]]=value
            elif name.startswith(self.ASR_TONE_PREFIX):
                tone[name[len(self.ASR_TONE_PREFIX):]]=value
            elif not name.isdigit():   # digit names = revert-history, not ASR
                transcriptions[name]=value
        return transcriptions,ipa,tone,md5
    def wipe_drafts(self):
        """Remove every ASR-namespace annotation from THIS form node (staleness
        redraft). Bounded to this node per ADR 0002 — annotations on other forms
        (e.g. revert-history 0,1,2 on the analang data form) are a different node
        and untouched. Digit-named annotations here are preserved defensively."""
        if not hasattr(self,'annotations'):
            self.getannotations()
        for name in list(self.annotations):
            if name.isdigit():
                continue
            try:
                self.remove(self.annotations[name])
            except ValueError:
                pass
        self.getannotations()
    def persist_drafts(self,transcriptions=None,ipa=None,tone=None,md5=None):
        """Write ASR drafts as annotations on this audio form (ADR 0002). If md5
        is given and differs from the stored md5 (or none is stored — e.g. a
        re-recording), wipe this form's ASR annotations first: latest audio wins.
        Empty candidate strings are skipped. Idempotent: re-running with more
        models just fills gaps."""
        if not hasattr(self,'annotations'):
            self.getannotations()
        transcriptions=transcriptions or {}
        ipa=ipa or {}
        tone=tone or {}
        if md5 is not None and self.annotationvalue(self.ASR_MD5)!=md5:
            self.wipe_drafts()
        for repo,text in transcriptions.items():
            if text:
                self.annotationvalue(repo,text)
        for repo,text in ipa.items():
            if text:
                self.annotationvalue(self.ASR_IPA_PREFIX+repo,text)
        for repo,text in tone.items():
            if text:
                self.annotationvalue(self.ASR_TONE_PREFIX+repo,text)
        if md5 is not None:
            self.annotationvalue(self.ASR_MD5,md5)
    def textquoted(self):
        r=quote(self.textnode.text)
        # A LIFT translation IS the gloss: no label, typed or not.
        shownot=['lc','example','translation','Frame translation']#lx?
        if hasattr(self.parent,'ftype') and self.parent.ftype not in shownot:
            r+="("+self.parent.ftype+")"
        return r
    def textvalue(self,value=None):
        if value is not None: #leave room to clear value with False
            # log.info("Setting textvalue to '{}' ({})".format(value,type(value)))
            self.textnode.text=value
        else:
            return self.textnode.text
    def revertif(self,expressions=None,bad_values=[]):
        # f=self.textvalue()
        if not (f:=self.textvalue()):
            return #nothing to do without form
        # d=self.annotationvaluedict()
        if '0' not in (d:=self.annotationvaluedict()) or f == d['0']: 
            #can't revert form without
            return #NO
        if expressions and any([expression in f for expression in expressions]):
            print('\n'.join([str(x)+'\t'+str(y) for x,y in d.items()]))
            fd='; '.join([str(x)+':'+str(y) for x,y in d.items()
                        if x.isdigit() and int(x) in range(4)])
            r=input(f"Do you want to revert {f} to {fd}? (0/n)")
            if not r.lower() == 'n':
                print("Reverting form")#sense.revertftypelang(ftype,lang)
                if r not in d or not r.isdigit():
                    r='0'
                self.textvalue(d[r])
                for k in [i for i in d if i.isdigit() and int(i) > int(r)]:
                    print(f"Reverting {k}={d[k]}")
                    self.remove(self.annotations[k]) # pull object from XML
                    del self.annotations[k] # pull key from Python dict
            else:
                print("Not reverting form")
        if bad_values:
            bad_items=[i for i in d.items() if i[1] in bad_values]
            if bad_items:
                fbad_items=', '.join([str(x)+'='+str(y) for x,y in bad_items])
                r=input(f"Do you want to remove {fbad_items}? (Y/n)")
                if not r.lower() == 'n':
                    for k,v in bad_items:
                        print(f"Reverting {k}={v}")
                        self.remove(self.annotations[k]) # pull object from XML
                        del self.annotations[k] # pull key from Python dict
                    print('Final:',self.annotationvaluedict())
                else:
                    print("Not reverting annotations")
        self.db.write()
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']=kwargs.get('tag','form')
        super(Form, self).__init__(parent, node, **kwargs)
        self.gettext()
        self.getannotations()
        self.lang=self.get("lang")
class FormParent(Node):
    def getanalang(self):
        return self.db.analang
    def getlang(self,lang=None,machine=False): #,shortest=False
        """The number of languages in FormParent forms doesn't really tell what
        makes a good default language choice. Some fields typically only have
        one form, in a given language (e.g., 'translation' and
        Fields with ftype=verification, tone, cvprofile, or location).
        Other fields (e.g., lc, lx, pl, imp, example) normally take
        multiple forms ()"""
        # this allows forms to be specified for any lang, so long as there is
        # just one. Ultimately, we should specify which language these fields
        # should be encoded in, and what to do when the UI lang is different.
        # right now, this is most relevant for tone and location fields, which
        # are not really language specific (though may be specified in one lang
        # or another)
        if lang:
            # log.info("using lang specified: {}".format(lang))
            return lang
        # langs=list(self.parent.entry.lc.langs()) #languages of forms already present
        analang=self.getanalang()
        # min(list(self.parent.entry.lc.langs()),key=len)
        # self.parent.entry.lc.getlang(shortest=True)
        # if shortest:
        #     return min(langs,key=len)
        """Fields with variable ftypes are used for pl and imp, each of which
        can have at least analang and audiolang form nodes. Those are currently
        made by methods that require lang be specified. When updated to use
        they should be wrapped by a method that maintains this requirement."""
        if isinstance(self, Field):
            possibles=list(self.langs()) #This is self.forms.keys()
            # tone/cvprofile carry BOTH a human form and a machine (…_MT) form, so
            # the form-lang is determined by (analang, machine) — compute it
            # explicitly, BEFORE the single-form default. Otherwise, when only one
            # form is present (e.g. the plain cvprofile deleted, leaving the …_MT),
            # a no-lang read would fall to that lone form and answer the WRONG one
            # (the cvprofile plain-vs-_MT bug). The `machine` kwarg threads through
            # fieldvalue/textvaluebylang so callers pick human vs machine.
            if 'tone' in self.ftype:
                return self.db.tonelangname(analang,machine=machine)
            elif 'cvprofile' in self.ftype:
                return profilelang(analang,machine=machine)
            elif len(possibles) == 1:
                return possibles[0]
            elif 'verification' in self.ftype:
                return pylang(analang)
                # log.info("using verification pylang {}".format(lang))
            elif self.ftype in ['location', 'SILCAWL']:
                return self.annotationlang
            elif analang in possibles:
                return analang
            else:
                log.error("Apparently I left a field type off the list? "
                            "Plural and imperative fields need lang specified. "
                            f"({self.ftype})")
                raise
        elif isinstance(self, (Lexeme, Citation)):
            return analang
        elif isinstance(self, (Example, Definition, Translation,Pronunciation)):
            log.error(f"{type(self)} node is asking for a language; this "
                        "should already be specified.")
            raise
        else:
            log.error("Apparently I left a node type off the list? "
                        f"({type(self)})")
            raise
            # log.info("returning shortest lang ({}) of {}".format(lang,langs))
    def langftypecode(self,lang):
        return '_'.join([lang,self.ftype])
    def stripftypecode(self,x):
        return x.removesuffix('_'+self.ftype)
    def textvaluedict(self):
        return {lang:self.forms[lang].textvalue()
                for lang in self.forms}
    def textquotedbylang(self,lang):
        try:
            return self.forms[lang].textquoted()
        except KeyError:
            return None
    def textvaluebylang(self,lang=None,value=None,machine=False):
        if not lang:
            lang=self.getlang(lang,machine=machine)
        if lang not in self.forms:
            # log.info(f"Missing '{lang}' lang in textvaluebylang: {self.forms=}")
            if value is not None: #only make if we're populating it, allow ''
                self.forms[lang]=Form(self,attrib={'lang':lang})
            else:
                return None
        if value is False:
            self.remove(self.forms[lang])
            del self.forms[lang]
            return
        return self.forms[lang].textvalue(value)
    def annotationvaluedictbylang(self,lang):
        return self.forms[lang].annotationvaluedict()
    def annotationkeysbylang(self,lang):
        lang=self.getlang(lang) #This might be better more internally
        try:
            return self.forms[lang].annotationkeys()
        except KeyError:
            pass #make this check easy on the log; it iterates over all senses
            # log.error(f"{self.sense.id}-{self.ftype} has no {lang} form "
            #             f"(only {self.forms.keys()})")
        except Exception as e:
            log.error(f"annotationkeysbylang Exception! ({e})")
    def annotationkeyinlang(self,check,lang=None):
        lang=self.getlang(lang) #This might be better more internally
        keys=self.annotationkeysbylang(lang)
        return keys and check in keys
    def annotationvaluebylang(self,lang,name,value=None):
        lang=self.getlang(lang) #This might be better more internally
        try:
            return self.forms[lang].annotationvalue(name,value)
        except KeyError:
            if value:
                log.error(f"{self.sense.id}-{self.ftype} has no {lang} form; "
                        f"can't apply {value=} (only {self.forms.keys()})")
        except Exception as e:
            log.error("annotationvaluebylang Exception! ({})".format(e))
    def annotationremovebylang(self,lang,name):
        """Remove annotation `name` from this field's `lang` form (the whole
        element). True if one was removed; False when absent."""
        lang=self.getlang(lang)
        try:
            return self.forms[lang].removeannotation(name)
        except KeyError:
            return False
    def checkforsecondchildanylang(self,lang):
        if len(self.findall('form')) > 1:
            log.error("{} node in entry {} has multiple forms. "
                    "While this is legal LIFT, it is probably an error, and "
                    "will lead to unexpected behavior."
                    "".format(self.tag,self.parent.entry.guid,lang))
    def checkforsecondchildbylang(self):
        for lang in self.forms:
            if len(self.findall('form[@lang="{}"]'.format(lang))) > 1:
                try:
                    num=self.find('field[@type="location"]/form/text').text
                except AttributeError:  # find() returned None
                    num="?"
                guid=(self.parent.entry.guid if hasattr(self.parent,'entry')
                                            else self.parent.guid)
                log.error(f"{self.tag} node {num} in entry {guid} has multiple "
                    f"forms for '{lang}' lang. While this is legal LIFT, "
                    "it is almost certainly an error, and will lead to "
                    "unexpected behavior.")
                forms=self.findall(f'form[@lang="{lang}"]')
                texts=[i.find('text').text for i in forms
                                                if hasattr(i.find('text'),'text')]
                if texts and texts[0] == texts[1]:
                    log.info(f"texts {texts[0]} & {texts[1]} are the same, so "
                        "deleting the second")
                    self.remove(forms[1])
                elif set('/\\')&set(texts[0]) or set('/\\')&set(texts[1]):
                    absolute=file.absolute_of_other(*texts[:2])
                    if absolute:
                        log.info(f"texts '{texts[0]}' & '{texts[1]}' are not "
                        f"the same, but {absolute} seems to be an absolute (or "
                        "more absolute) version of the other, so removing it.")
                        self.remove(forms[texts.index(absolute)])
                    else:
                        log.info(f"texts '{texts[0]}' & '{texts[1]}' are not "
                            "the same. At least one seems to contain "
                            "a directory, but I can't find an absolute path "
                            "to remove.")
                else:
                    log.info(f"texts '{texts[0]}' & '{texts[1]}' are not "
                        "the same, and neither seems to contain a directory,"
                        "so I'm not sure what to do.")
    def getforms(self):
        self.forms={
                    lang:Form(self,self.find('form[@lang="{}"]'.format(lang)))
                        for lang in [i.get('lang')
                                    for i in self.findall('form')]
                        if lang
                    }
        self.checkforsecondchildbylang()
    def langs(self):
        return self.forms.keys()
    def formattedbylang(self,lang,frame):
        """This function is safe to give formatted analang material, since it
        is not used for glosses, which are Form nodes, not FormParent nodes"""
        t=self.textvaluebylang(lang)
        if t and frame:
            try: #process analang correctly, if distinct
                t=rx.framerx.sub(t,frame[self.langftypecode(lang)])
            except KeyError:
                t=rx.framerx.sub(t,frame[lang])
        return t
    def formatted(self,analang,glosslangs,ftype=None,frame=None,**kwargs):
        # Don't die on showtonegroup
        # same_form, not !=: a second form's node has the FIELD NAME as its
        # type ('Plural') while callers pass the code ('pl'), or the reverse.
        sense=getattr(self,'sense',None)
        def _same(a):
            if a == self.ftype:
                return True
            try:
                return bool(sense) and sense.same_form(a,self.ftype)
            except Exception:
                return False
        if (ftype and not _same(ftype)) or (frame and 'field' in frame and
                                                not _same(frame['field'])):
            try:
                log.error("Problem; asked for ftype {}, but working on {} node "
                        "with {} frame"
                        "".format(ftype,self.ftype,frame.get('field')))
            except AttributeError:
                log.error("Problem; asked for ftype {}, but working on {} node "
                        "with no frame".format(ftype,self.ftype))
            return
        l=[self.formattedbylang(analang,frame)]
        if not [i for i in l if i]:
            log.info("No {} form found; just giving glosses".format(ftype))
        try:
            for lang in [i for i in glosslangs
                            if i in self.sense.glosses]:
                for g in self.sense.formattedgloss(lang,ftype,frame,quoted=True):
                    #This is always a list
                    if self.ftype == 'pl':
                        g+=_(" (pl)")
                    elif self.ftype == 'imp':
                        g+="!"
                    l.append(g)
            return ' '.join([i for i in l if i]) #put it all together
        except IndexError:
            log.info(_("This entry doesn’t seem to have a sense."))
        except AttributeError:
            log.info(_("This doesn’t seem to be called on a child of entry "
                    "({entry} child of {parent}), or the entry’s first sense ({sense}) doesn’t "
                    "have gloss languages ({glosses})."
                    ).format(entry=type(self),parent=type(self.parent),
                            sense=self.sense.id,
                            glosses=self.sense.glosses.keys()))
    def getsense(self):
        if hasattr(self.parent,'senses') and self.parent.senses:
            # we want a common reference point for glosses, first sense is OK
            self.sense=self.parent.sense
    def glossbylang(self,lang):
        return ', '.join(self.parent.sense.formattedgloss(lang))
    def hassoundfile(self,recheck=False):
        """self.audiofileisthere is stored and read here both for lexical and
        example fields."""
        """"These attributes are not stored in lift; they depend on the work
        environment, so are set on each use. audiodir should be the
        fully qualified filesystem path, not a relative one (e.g., 'audio')"""
        """A value 'story.ogg#t=12.340,12.810' (W3C media fragment) is a span of
        a longer recording, as text words have (one recording, no cut files):
        audiofileURL is then the recording and audiospan (start, end) in
        seconds; audiospan is None for a whole file."""
        if hasattr(self,'audiofileisthere') and not recheck:
            return self.audiofileisthere
        self.audiospan=None
        if rel:=self.textvaluebylang(self.db.audiolang):
            rel,span=split_media_fragment(rel)
            # try: #get audiofileURL or fail
            abs=file.getdiredurl(self.db.audiodir,rel)
                                # self.textvaluebylang(self.db.audiolang))
            # log.info(f"Working with absolute audio filename: {abs}")
            if bool(abs) and file.exists(abs):
                self.audiofileisthere=True
                self.audiofileURL=abs
                self.audiospan=span
                return True
        self.audiofileisthere=False #If not in lift *and* file system
    def __init__(self, parent, node=None, **kwargs):
        super(FormParent, self).__init__(parent, node, **kwargs)
        self.getforms()
        self.getsense()
        self.ftype=self.get('type',self.tag)
        self.annotationlang=parent.annotationlang
class Gloss(Form):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='gloss'
        super(Gloss, self).__init__(parent, node, **kwargs)
        self.lang=self.get("lang")
class Translation(FormParent):
    """From Docs: Each translation is of a single type and contains all the
    translations of that type into multiple languages and writing systems."""
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='translation'
        # kwargs['attrib']={'type':'Frame translation'}
        super(Translation, self).__init__(parent, node, **kwargs)
        self.set('type','Frame translation')
        # FormParent read ftype before the type above existed, so a NEW node
        # got its tag ('translation'), and textquoted() showed every gloss
        # as "‘gloss’(translation)" (2026-10-19).
        self.ftype='Frame translation'
class Field(FormParent):
    def consolidate_forms_by_lang(self):
        """Repair a single-form-per-lang field that a collab merge left with
        DUPLICATE same-lang forms (2026-07-10, 'wife': one ['V1=ai','C2=f'] +
        28× ['V1=ai','C1=wh'] — two devices verified different checks, the
        merge kept both forms, then re-duplicated one across later merges).
        Reads/writes only ever see self.forms[lang] (the document-FIRST node
        getforms wrapped), so the duplicates silently shadow real data.

        UNION the code lists across duplicates into that survivor; a check
        whose value CONFLICTS across duplicates (V1=a vs V1=b) is dropped
        entirely — it must re-verify. Remove the extra form nodes. Idempotent;
        cheap when there are no duplicates. Persists at the next write."""
        for lang in list(self.langs()):
            dupes=[f for f in self.findall('form') if f.get('lang')==lang]
            if len(dupes)<2:
                continue
            merged={}; order=[]; conflicted=set()
            for f in dupes:
                t=f.find('text')
                raw=t.text if t is not None else None
                try:
                    codes=xmlfns.stringtoobject(raw) if raw else []
                except Exception:
                    codes=[]
                for code in codes:
                    parts=str(code).split('=') #compound checks: split on LAST =
                    c,v='='.join(parts[:-1]),parts[-1]
                    if c in merged and merged[c]!=v:
                        conflicted.add(c)
                    elif c not in merged:
                        merged[c]=v; order.append(c)
            keep=['{}={}'.format(c,merged[c]) for c in order
                    if c not in conflicted]
            survivor=self.forms[lang] #the wrapped document-first node
            for f in dupes:
                if f is not survivor:
                    self.remove(f)
            survivor.textvalue(str(keep))
            log.warning("Consolidated %d duplicate %r forms in '%s' of %s: "
                        "kept %s%s", len(dupes), lang, self.ftype,
                        getattr(self.parent,'id',self.parent), keep,
                        ' (dropped conflicting checks {})'.format(
                            sorted(conflicted)) if conflicted else '')
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='field'
        super(Field, self).__init__(parent, node, **kwargs)
        self.ftype=self.get('type',kwargs.get('ftype')) #make a field with kwargs
        # log.info("Made field with type {}, texts {}".format(self.ftype,
        #                                                 self.textvaluedict()))
class Definition(FormParent):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='definition'
        super(Definition, self).__init__(parent, node, **kwargs)
class Lexeme(FormParent):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='lexical-unit'
        super(Lexeme, self).__init__(parent, node, **kwargs)
        self.ftype='lx'
class Citation(FormParent):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='citation'
        super(Citation, self).__init__(parent, node, **kwargs)
        self.ftype='lc'
class FieldParent(object):
    """This is needed because some fields are under Entry, others under sense"""
    def checkforsecondfieldbytype(self,type,tag=None):
        """This just logs an error with a return if found"""
        if not tag:
            tag='field'
        if len(self.findall('{}[@type="{}"]'.format(tag,type))) > 1:
            values=[i.textvaluebylang() for i in self.findall(f'{tag}[@type="{type}"]')]
            log.error("{} node in entry {} has multiple {} nodes of '{}' type. "
                    "While this is legal LIFT, it is probably an error, and "
                    f"will lead to unexpected behavior. ({values=})"
                    "".format(self.tag,self.entry.guid,tag,type))
            return 1
    def getfields(self):
        """This converts XML field nodes to Field objects, and indexes them
        under this parent."""
        # log.info(f"FieldParent {self.tag} field types: {[i.get('type')
        #                                     for i in self.findall('field')]}")
        # self.fields={node.ftype:node for node in self
        #                 if isinstance(node,Node) #I.e., already brought in
        #                 and nod.tag == 'field'
        #             }
        # use the above updated with this if fields aren't picked up correctly
        self.fields={
                    node.get('type'):Field(self,node)
                        for node in self.findall('field')
                        if not isinstance(node,Node) #I.e., already brought in
                    }
        # log.info(f"FieldParent {self.tag} getfields {self.fields=}")
        for type in self.fields:
            self.checkforsecondfieldbytype(type)
    def newfield(self,type,lang=None,value=None):
        """use fieldvalue below"""
        raise
        if not value:
            log.info(_("We normally shouldn’t create empty fields: {lang}/{value}")
                    .format(lang=lang, value=value))
        if type in self.fields:
            log.error(_("There is already a {type} field here! ({fields})")
                    .format(type=type, fields=self.fields))
            return
        self.fields.update({type:Field(self,type=type)}) #make field
        # without lang here, annotationlang is used; value=None does nothing
        self.fields[type].textvaluebylang(lang=lang,value=value) #set value?
    def fieldvalue(self,type,lang=None,value=None,machine=False):
        """lang=None is OK for fields with just one form@lang node, or if
        self.ftype contains 'verification', 'tone', 'cvprofile', 'location',
        or 'SILCAWL'. For 'tone'/'cvprofile' (which carry both a human and a
        machine …_MT form) pass machine=True/False to pick the form — getlang
        resolves it by (analang, machine) rather than by whichever form exists."""
        try:
            assert isinstance(self.fields[type],et.Element)
            # log.info("found ET node")
        except (AssertionError,KeyError):
            found=self.find(f'field[type="{type}"]')
            # log.info(f"found new XML node {found}")
            if isinstance(found,et.Element) or value:
                if isinstance(found,et.Element):
                    val_lang = found.getlang()
                    val_val = found.textvaluebylang()
                    log.error(_("This should never happen; somehow an XML field "
                        "was not picked up on boot, but was found just now. "
                        "type: {type}, lang: {lang}, "
                        "value: {value}, "
                        "parent: {parent}").format(type=type, lang=val_lang, value=val_val, parent=self.parent))
                    raise
                if self.checkforsecondfieldbytype(type):
                    log.error(_("This should definitely never happen; somehow "
                        "multiple XML fields are found with type {type}.")
                        .format(type=type))
                # node=None creates a new field node, forms nodes below
                self.fields.update({type:Field(self,node=found,type=type)})
                self.checkforsecondfieldbytype(type) #b/c new field made
            else:
                return None
        # specify value as kwarg because not specifying lang
        fv=self.fields[type].textvaluebylang(lang=lang,value=value,machine=machine)
        # log.info(f"fieldvalue returning {fv=} for {self.sense.id}-{type}")
        return fv
    def __init__(self):
        # log.info("Initializing field parent for {}".format(self))
        if not hasattr(self,'annotationlang'):
            self.annotationlang=self.parent.annotationlang
        self.getfields()
        # log.info("Initialized field parent for {}".format(self))
class Example(FormParent,FieldParent):
    def locationvalue(self,loc=None):
        """No-lang fieldvalue: safe ONLY while 'location' is single-form (one
        form-lang). If 'location' ever gains a second form-lang, pin the lang
        here — see cvprofilevalue for the trap this avoids."""
        return self.fieldvalue('location',value=loc)
    def tonevalue(self,value=None,machine=False):
        """Tone on this example's 'tone' field. machine=False → human form;
        machine=True → …_MT machine-transcription form (getlang resolves by
        (analang, machine), like cvprofile)."""
        # log.info("Fields @tonevalue: {}".format(self.fields))
        return self.fieldvalue('tone',value=value,machine=machine)
    def translationvalue(self,lang=None,value=None):
        try:
            assert isinstance(self.translation,et.Element)
            return self.translation.textvaluebylang(lang,value) # w/wo value
        except AssertionError:
            if value: #don't make field if not setting value
                # log.info(f"Adding new translation field {lang} = {value} ({e})")
                t=Translation(self)
                t.textvaluebylang(lang,value)
            else:
                return None
    def glossbylang(self,lang):
        return self.translationvalue(lang)
    def lastAZTsort(self):
        try:
            assert isinstance(self.lastsort,et.Element)
        except (AssertionError,AttributeError):
            found=self.find('trait[@name="Latest A-Z+T Sort"]')
            self.lastsort=Trait(self, found, name="Latest A-Z+T Sort")
        return self.lastsort.myvalue(getnow())
    def setguid(self):
        # only do this on sorting!
        self.set('source','AZT sorted first on {}'.format(getnow()))
    def getguid(self):
        self.get('source')
    def gettranslations(self):
        #There may be other @types of translation nodes; we use this one.
        self.translation=Translation(self,self.find(
                                    'translation[@type="Frame translation"]'))
        self.checkforsecondfieldbytype("Frame translation",tag='translation')
    def formatted(self,analang,glosslangs,showtonegroup=False,**kwargs):
        # **kwargs is so we don't die on ftype, frame args
        l=[]
        if showtonegroup:
            try:
                int(self.tonevalue())  #only for named groups
            except ValueError:
                l.append(self.tonevalue())
        l.append(self.textvaluebylang(analang))
        for lang in glosslangs:
            l.append(self.translation.textquotedbylang(lang))
        return ' '.join([i for i in l if i]) #put it all together
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='example'
        super(Example, self).__init__(parent, node, **kwargs)
        self.entry=parent.entry #make a common reference point for sense/entry
        self.sense=parent
        FieldParent.__init__(self) #tone and location values
        # log.info("Example fields: {}".format(self.fields))
        # These two are collected by FieldParent:
        self.checkforsecondfieldbytype('location')
        self.checkforsecondfieldbytype('tone')
        self.gettranslations()
class Pronunciation(FormParent,FieldParent):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='pronunciation'
        super(Pronunciation, self).__init__(parent, node, **kwargs)
        self.entry=parent.entry #make a common reference point for sense/entry
        FieldParent.__init__(self) #tone and location values
        # These two are collected by FieldParent:
        self.checkforsecondfieldbytype('location')
        self.checkforsecondfieldbytype('tone')
class Illustration(ValueNode):
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='illustration'
        super(Illustration, self).__init__(parent, node, **kwargs)
        self.valuename='href'
class Sense(Node,FieldParent):
    def getglosses(self):
        """This differs from a FormParent, in that self.glosses contains
        a list of objects, as multiple gloss entries seem to be a thing"""
        self.glosses={
                    lang:[Gloss(self,i) for i in self
                        if i.tag == 'gloss' and lang==i.get('lang')
                        ]
                            for lang in [i.get('lang') for i in self]
                            if lang
                    }
        # log.info("Found {} gloss(es)".format(len(self.glosses)))
        # log.info("Found gloss(es): {}".format(self.glosses))
        # Openclipart only has English keywords
        # This should give appropriate splitting on commas,
        # without extra spaces, nor splitting phrases by spaces
        self.collectionglosses=[rx.noparens(i).strip()
                                    for k in self.sense.glosses.get('en',[])
                                    if k.textvalue()
                                    for i in k.textvalue().split(',')
                                ]
        self.collectionglossesunderlined=rx.urlok('_'.join([rx.slashdash(i)
                                        for j in self.collectionglosses
                                        for i in j.split()
                                        if i]))
        rootimgdir='images/toselect/'
        if not os.path.isdir(rootimgdir):
            from images.to_select_update import ensure_available
            ensure_available()
            # Whatever was just downloaded is not in any cached listing.
            file.forget_directory(rootimgdir)
        #These first two depend on real directories being there
        # if self.db.word_list_field_name is set, 
        # self.word_list_n should be a True int()
        # CACHED: this runs for EVERY SENSE, and the uncached form re-read
        # `images/toselect/` each time — 2.82s of the LIFT load on Kent's
        # 1700-entry Demo, which was the whole of what remained after the
        # comprehension fixes (the rescan-instead-of-grouping item). The
        # directory is static for a session; `ensure_available` above is the
        # one thing that can change it, and it drops the cache.
        if self.word_list_n:
            self.imgselectiondir=[i for i in file.getfilesofdirectory_cached(
                            rootimgdir,
                            regex='_'.join([self.word_list_n,
                                            self.collectionglossesunderlined])+'*'                                )]
        elif self.collectionglossesunderlined:
            self.imgselectiondir=[i for i in file.getfilesofdirectory_cached(
                                    rootimgdir,
                                    regex='*_'+self.collectionglossesunderlined)]
        if self.imgselectiondir: #unlist if there
            self.imgselectiondir=self.imgselectiondir[0]
            return
        if self.word_list_n and self.collectionglosses and not self.imgselectiondir:
            bits=[self.word_list_n, self.collectionglossesunderlined]
            # log.info("I didn't find a real directory present, but I'm ready "
            # "to write to {}".format(''.join([rootimgdir,'_'.join(bits)])))
            self.imgselectiondir=file.makedir(''.join([ #This may not be a real directory
                                                rootimgdir,
                                                '_'.join(bits)
                                                ]))
            return
    def imagename(self):
        # log.info("Making image name")
        affix='.png' #not sure why this isn't there already...
        if self.word_list_n:
            return '_'.join([self.word_list_n,
                            self.collectionglossesunderlined])+affix
        else:
            return '_'.join([self.id,self.collectionglossesunderlined])+affix
    def glossbylang(self,lang):
        """This returns just the first, to be compatible with
        example.glossbylang"""
        gs=self.glossvaluesbylang(lang)
        if gs:
            return gs[0]
    def glossvaluesbylang(self,lang):
        try:
            assert isinstance(self.glosses[lang][0],et.Element)
            return [i.gettext() for i in self.glosses[lang]]
        except KeyError:
            # log.info("No gloss for lang {}".format(lang))
            pass
    def getdefinitions(self):
        self.definition=Definition(self,self.find('definition'))
        self.checkforsecondchild('definition')
    def newexample(self,loc,frame,analang,glosslangs,tonevalue):
        if loc in self.examples:
            log.error(_("There is already a {location} example here! ({examples})")
                    .format(location=loc, examples=self.examples))
            return
        self.examples.update({loc:Example(self)})
        # without lang here, annotationlang is used; value=None does nothing
        formvalue=self.formattedform(analang,
                                    # ftype, #shouldn't be needed
                                    frame=frame)
        self.examples[loc].textvaluebylang(lang=analang,value=formvalue) #form
        self.examples[loc].tonevalue(tonevalue)
        self.examples[loc].locationvalue(loc)
        for g in glosslangs:
            for f in self.formattedgloss(g,frame=frame)[:1]: #don't put multiples here
                self.examples[loc].translationvalue(g,f)
        self.examples[loc].setguid()
        self.examples[loc].lastAZTsort()
        # prettyprint(self.examples[loc])
    def getexamples(self):
        # log.info("getting examples for sense {}".format(self.id))
        # actual locations found in actual examples:
        locations=list(set([i.text for i in self.findall(
                            'example/field[@type="location"]/'
                            'form/text')
                            ]))
        if locations:
            exs={}
            # log.info("Locations: {}".format(locations))
            for loc in locations:
                # log.info("Examples ({}): {}".format(loc,
                #                         [i for i in self.findall('example')
                #                         if i.findtext('field[@type="location"]/'
                #                                     'form/text') == loc
                #                         ]))
                # for python 3.7+, use
                # self.find(
                #             'example/field[@type="location"]/'
                #             'form/text[.="{}"]/../../..'.format(loc))
                exs[loc]=[i for i in self.findall('example')
                                if i.findtext('field[@type="location"]/'
                                            'form/text') == loc
                            ]
                if len(exs[loc]) == 1:
                    continue
                elif len(exs[loc]) > 1:
                    log.error(_("{tag} node in entry {guid} has multiple examples with "
                                "location {loc}. While this is legal LIFT, it is probably an error, "
                                "and will lead to unexpected behavior.").format(tag=self.tag, guid=self.parent.guid, loc=loc))
                else:
                    log.error(_("{tag} node in entry {guid} has no examples with "
                                "location {loc}? This is a logical error in A−Z+T ").format(tag=self.tag, guid=self.parent.guid, loc=loc))
                    raise
        # only make location keys with examples where found
        self.examples={loc:Example(self, exs[loc][0]) for loc in locations}
    def getphrase(self):
        """A text word's phrase: the example marked with a PHRASE_TRAIT trait
        (value: the phrase's guid in the texts file), with the phrase text and
        its audio span. It has no location field, so it is never a tone frame
        example (getexamples), and isn't counted as one (getfieldswsoundfiles).
        None for an ordinary sense."""
        node=self.find(f'example/trait[@name="{PHRASE_TRAIT}"]/..')
        self.phrase=Example(self,node) if node is not None else None
    def getcareful(self):
        """A text word said again on its own: the example marked with a
        CAREFUL_TRAIT trait. The word's own audio stays its span of the text
        (Kent, 2026-11-06); this is extra, and what |> plays when there.
        None until recorded."""
        node=self.find(f'example/trait[@name="{CAREFUL_TRAIT}"]/..')
        self.careful=Example(self,node) if node is not None else None
    def newcareful(self,analang,audiolang=None):
        """Make (or return) the careful-speech example, its form a copy of
        the citation form; the recording's audio form goes on it after. A
        new take replaces the old: its `audiolang` form is removed here."""
        if self.careful is not None and audiolang:
            for f in self.careful.findall(f"form[@lang='{audiolang}']"):
                self.careful.remove(f)
            self.careful.getforms()
        if self.careful is None:
            self.careful=Example(self)
            lc=getattr(self.entry,'lc',None)
            text=lc.textvaluebylang(analang) if lc is not None else None
            if text:
                self.careful.textvaluebylang(lang=analang,value=text)
            Trait(self.careful,name=CAREFUL_TRAIT).set('value',getnow())
        return self.careful
    def getpssubclass(self):
        for n in self.findall('trait[@name="{}-infl-class"]'
                                ''.format(self.psvalue())):
            self.pssubclass=Trait(self,n) #only if found
    def tonevaluebyframe(self,frame,value=None):
        try:
            return self.examples[frame].tonevalue(value)
        except KeyError:
            # log.info("There is no {} example in sense {}".format(frame,self.id))
            pass
    def cvprofileuservalue(self,ftype='lc',value=None):
        """UNUSED (defined, no callers as of 1.3.92). The no-lang fieldvalue
        calls below are safe ONLY while 'cvprofile-user_<ftype>' is single-form.
        If this is revived AND ever gains a second form-lang (as cvprofile_lc did
        with …_MT), pin the lang — see cvprofilevalue."""
        type='cvprofile-user_'+ftype
        if value:
            log.info(_("setting {id} to {type} = {value}")
                    .format(id=self.id, type=type, value=value))
        else:
            val_fv = self.fieldvalue(type,value=value)
            log.info(_("returning {id} {type} value: {value}")
                    .format(id=self.id, type=type, value=val_fv))
        #w/o lang, 'value' must be kwarg:
        return self.fieldvalue(type,value=value)
    def cvprofilevalue(self,ftype='lc',value=None,machine=False):
        """The CV profile on the cvprofile_<ftype> field. machine=False → the
        plain …-x-cvprofile form (the user-confirmed profile / sorting result);
        machine=True → the …-x-cvprofile_MT form (the raw machine analysis). The
        `machine` kwarg threads down to getlang, which resolves the form by
        (analang, machine) — NOT by whichever form happens to exist — so reading
        the plain value returns None when only the _MT form is present (the bug
        that made unprofiled words look profiled: no affirm trigger, affirm's !=m
        guard skipping them, segmental sorts reading raw machine as confirmed)."""
        return self.fieldvalue('cvprofile_'+ftype,value=value,machine=machine)
    def cvprofilemachinevalue(self,ftype='lc',value=None):
        """The machine-analyzed (computed) profile — the …-x-cvprofile_MT form,
        alongside (never clobbering) the plain user-confirmed form. Thin wrapper
        over cvprofilevalue(machine=True). See the sort-syllables design."""
        return self.cvprofilevalue(ftype,value=value,machine=True)
    def uftonevalue(self,value=None,machine=False):
        """Underlying-form tone on the 'tone' field. machine=False → the human
        form; machine=True → the …_MT machine-transcription form (getlang resolves
        by (analang, machine), like cvprofile). value must be the kwarg — see
        1.3.92 (positionally it landed in fieldvalue's `lang` slot)."""
        return self.fieldvalue('tone',value=value,machine=machine)
    def ufgroup(self):
        """The UF tone group a word is IN: the human form (a user's join or
        rename) if there is one, else the machine form (the analysis draft).
        Kent, 2026-10-13 (D3): "put our analysis into machine codes, then the
        joined and renamed forms into data fields"."""
        return self.uftonevalue() or self.uftonevalue(machine=True)
    def samesortvalue(self,value=None):
        """The id of the sameSort set this sense belongs to, or None. value='':
        leave the set (the trait goes). Only the trait is stored here; what a
        set means for sorting is the sort engine's (backend/core/samesort.py)."""
        found=self.find(f'trait[@name="{SAMESORT_TRAIT}"]')
        if value == '':
            if found is not None:
                self.remove(found)
            return None
        if value:
            if found is None:
                found=Trait(self,name=SAMESORT_TRAIT)
            found.set('value',value)
        return found.get('value') if found is not None else None
    def pssubclassvalue(self,value=None):
        try:
            assert isinstance(self.pssubclass,et.Element)
        except (AssertionError,AttributeError):
            found=self.find('trait[@name="{}-infl-class"]'
                            ''.format(self.psvalue()))
            if isinstance(found,et.Element) or value:
                self.pssubclass=Trait(self,found,
                                    name="{}-infl-class".format(self.psvalue()))
                                    # value=value)
            else:
                return None
        return self.pssubclass.myvalue(value)
    def rmpsnode(self):
        if (hasattr(self,'ps') and isinstance(self.ps,et.Element)
                                and self.ps in self):
            self.remove(self.ps)
        else:
            log.info(_("psnode {ps} not found in sense {sense} ({id})")
                    .format(ps=self.ps, sense=self, id=self.id))
    def rmpssubclassnode(self):
        if isinstance(self.pssubclass,et.Element):
            self.remove(self.pssubclass)
        else:
            log.info(_("pssubclass {subclass} not found in sense {sense} ({id})")
                    .format(subclass=self.pssubclass, sense=self, id=self.id))
    def psvalue(self,value=None):
        try:
            assert isinstance(self.ps,et.Element)
        except (AssertionError,AttributeError):
            found=self.find('grammatical-info')
            if isinstance(found,et.Element) or value:
                self.ps=Ps(self, found)
            else:
                return None
        return self.ps.myvalue(value)
    def tonevaluedict(self):
        return {f: self.examples[f].tonevalue() for f in self.examples}
    # EDGE GROUPS ARE NAMED BY PLACE (Kent 2026-12-04). A word's edge segments keep
    # their sort group under the LOCATION ('#C', 'C#', '#V', 'V#', 'C1#V', 'V1#C';
    # backend/core/locations.py), not the check that sorts it in its profile (C1, C2 of
    # CVC): the name stays put when the profile changes, and a word with no profile yet
    # has one. Readers and writers still ask by check name ('C2' on CVC); these map it.
    # A check-named annotation written before (legacy) is read where the location has
    # none, and goes on the next write.
    def _edge_annotation_name(self,ftype,name):
        """The location `name` (a single-segment check, 'C2') sorts at this word's
        edge, under its current profile; None when it isn't an edge check here."""
        L=self._pool_locations()
        if not name or not L.SINGLE_CHECK.match(name):
            return None
        profile=self.cvprofilevalue(ftype)
        if not profile or profile=='Invalid':
            return None
        return L.edge_checks(profile).get(name)
    def _legacy_primitive(self,ftype,lang,loc,value):
        """'#C'/'C#' still holding the old PRIMITIVE (C/V, before the rename to #_/_#):
        not a group."""
        if loc not in ('#C','C#') or value not in ('C','V'):
            return False
        prim=self.PRIMITIVE_INITIAL if loc=='#C' else self.PRIMITIVE_FINAL
        return not self._rawannotation(ftype,lang,prim)
    def _rawannotation(self,ftype,lang,name,value=None):
        try:
            return self.ftypes[ftype].annotationvaluebylang(lang,name,value)
        except KeyError:
            return None
    def annotationvaluedictbyftypelang(self,ftype,lang):
        try:
            d=self.ftypes[ftype].annotationvaluedictbylang(lang)
        except KeyError:
            # log.info("No {} type to pull annotation dict from".format(ftype))
            return {}
        profile=self.cvprofilevalue(ftype) if d else None
        if not profile or profile=='Invalid':
            return d
        d=dict(d)
        for check,loc in self._pool_locations().edge_checks(profile).items():
            v=d.get(loc)
            if v and not self._legacy_primitive(ftype,lang,loc,v):
                d[check]=d.pop(loc)
            elif loc in d and loc not in ('#C','C#'):
                d.pop(loc) # empty: the check (legacy) answers, if it has a value
        return d
    def annotationkeysbyftypelang(self,ftype,lang):
        try:
            keys=self.ftypes[ftype].annotationkeysbylang(lang)
        except KeyError:
            # log.info("No {} type to pull annotation dict from".format(ftype))
            return []
        if not keys:
            return keys
        return list(self.annotationvaluedictbyftypelang(ftype,lang))
    def nodebyftype(self,ftype):
        """The form node for `ftype`: the app's CODE ('lc', 'pl') through
        `ftypes`, or else EXACTLY the entry field of that NAME ('Plural').

        A tone frame stores the field name (and keys its analysis-language
        text by it, `wmg_Plural`, which is that node's own langftypecode),
        while `ftypes` is keyed by code; looking the name up as a code found
        nothing, so defining or using a plural/imperative frame crashed
        (pre-workshop audit, 2026-10-13). The name is matched to THAT field
        only — never mapped to "whatever is the plural now": a language can
        have two plural fields, and a frame built on one must not pick up the
        other (Kent, 2026-10-13). None if this entry has no such field."""
        try:
            return self.ftypes[ftype]
        except (KeyError,TypeError):
            pass
        try:
            return self.entry.fields.get(ftype)
        except AttributeError:
            return None
    def same_form(self,a,b):
        """Do `a` and `b` (codes or field names) name the same form here?"""
        if a == b:
            return True
        na=self.nodebyftype(a)
        return na is not None and na is self.nodebyftype(b)
    def set_ftype(self,code,name):
        """Point `code` at the entry field called `name`; unset it if gone.

        TOLD, NEVER DERIVED. `lx` and `lc` are LIFT's own tags, so this class
        can build those itself. `pl` and `imp` are the app's codes for
        whichever fields a user decided hold plurals and imperatives, and
        this module has no way to know that and no business knowing it — so
        the caller that does supplies the mapping. `name` is the field's
        LIFT type string ('Plural', 'Pluriel', whatever the project uses);
        `code` is the app's shorthand for it.

        WHY THIS EXISTS AT ALL: `ftypes` was `{'lx':…, 'lc':…}` plus `'ph'`
        and nothing else, while a docstring below claimed pl and imp were
        added at boot, on naming the field and on creating one. No code did
        any of those, so every ftype-keyed read of a second form —
        `textvaluebyftypelang`, `nodebyftype`, `formattedform` — returned
        nothing, silently. Writing worked (`plvalue` takes the name), so the
        data went in and could not be read back by code. Fixed 2026-09-29.

        RE-POINTS RATHER THAN ACCUMULATES: renaming the field must not leave
        `pl` resolving to the field the user abandoned, so a name that names
        nothing here REMOVES the key rather than leaving the old one.

        Returns True when the code now resolves to a field."""
        if name and name in self.entry.fields:
            self.ftypes[code]=self.entry.fields[name]
            return True
        # Absent is the honest answer for an entry that has no such field
        # yet: `textvaluebyftypelang` then returns None and the collection
        # page reads the word as not yet collected, which it is.
        self.ftypes.pop(code,None)
        return False
    def textvaluebyftypelang(self,ftype,lang,value=None):
        if ftype in self.ftypes:
            return self.ftypes[ftype].textvaluebylang(lang,value)
        # try:
        # except KeyError:
        #     pass
            # log.info("No {} type ({})".format(ftype,self.ftypes))
    def annotationvaluebyftypelang(self,ftype,lang,name,value=None,raw=False):
        """An annotation on `ftype`'s form. An EDGE check's group ('C2' on CVC) is
        read and written under its location ('C#'); see _edge_annotation_name.
        raw=True: exactly `name`."""
        loc=None if raw else self._edge_annotation_name(ftype,name)
        if not loc:
            return self._rawannotation(ftype,lang,name,value)
        if value is None:
            v=self._rawannotation(ftype,lang,loc)
            if v and not self._legacy_primitive(ftype,lang,loc,v):
                return v
            return self._rawannotation(ftype,lang,name) # written before (legacy)
        out=self._rawannotation(ftype,lang,loc,value)
        if self._rawannotation(ftype,lang,name) is not None:
            self.annotationremovebyftypelang(ftype,lang,name) # the legacy copy goes
        return out
    def annotationremovebyftypelang(self,ftype,lang,name):
        """Remove the annotation exactly named `name` (no edge-location mapping)
        from `ftype`'s `lang` form. True if one was removed."""
        try:
            return self.ftypes[ftype].annotationremovebylang(lang,name)
        except KeyError:
            return False
    def get_word_list_n(self):
        if self.db.word_list_field_name in self.fields:
            self.word_list_n=self.fields[self.db.word_list_field_name].textvaluebylang()
        else:
            self.word_list_n=None
    def has_image_file(self):
        return file.exists(self.illustrationURI(write_to=True))
    def backfill_illustration(self):
        """Fill in this sense's illustration from its image-selection
        directory, preferring the shipped default image ('__' in the
        filename is the standard, .png first) — the same rule the
        recorder applies. Returns True when an image file is in place
        afterwards."""
        if not self.word_list_n:
            return False
        if self.has_image_file():
            return True
        if not self.illustrationvalue():
            self.illustrationvalue(self.imagename()) #new file name
        if not self.imgselectiondir:
            self.getglosses()
        #This should be ...azt/images/0000_glosses:
        dir=file.pathname_from_base_dir(self.imgselectiondir)
        if not file.exists(dir): #particular to each sense
            return False
        urls=file.getfilesofdirectory(dir)
        if not urls:
            return False
        ok=[i for i in urls if '__' in str(i) and '.png' in str(i)]
        if not ok:
            ok=[i for i in urls if '__' in str(i)]
        if not ok:
            ok=urls
        self.save_illustration_to_file(ok[0]) #first from whichever
        return True                           #prioritization succeeded
    def illustrationURI_or_default(self):
        """illustrationURI, backfilling from the sense's shipped default
        image when there is none: the display seam for pages that should
        show the default (or the no-image placeholder) rather than
        nothing."""
        url=self.illustrationURI()
        if url:
            return url
        if self.backfill_illustration():
            return self.illustrationURI()
    def illustrationURI(self,write_to=False,local_only=False):
        """1. File in lift node, if in db.imgdir, else
        2. url of resolved image online, by word list number, else
        3. file in lift node if set (even if not in db.imgdir - dead link)
        4. else default name from word list number
        Hence: privilege actual files, but always return writable path,
        so we can make this file where it aught to be.

        local_only: never consult the online (GitHub CAWL) resolver —
        after collection, only a user's explicit choice adds an image,
        so e.g. the sort presentation shows an image only if one is
        already on disk (and compiles), else moves on."""
        v=self.illustrationvalue() #get value in XML file
        if v:
            local=file.getdiredurl(self.db.imgdir,v)
            if file.exists(local):
                return local #return XML value if there
        if write_to:
            # if this is an URI to write to, return or construct a value,
            # even if missing (preserves original behaviour)
            if not v:
                v=self.imagename()
            return file.getdiredurl(self.db.imgdir,v)
        # Fall back to GitHub-hosted CAWL image if reading and
        # no local file
        if local_only:
            return
        if self.word_list_n:
            resolver=self.db.get_img_resolver()
            if resolver:
                url=resolver.get_url(self.word_list_n)
                if url:
                    return url
    def illustrationvalue(self,value=None):
        try:
            assert isinstance(self.illustration,et.Element)
            # if value:
            #     self.illustration.myvalue(value)
        except (AssertionError,AttributeError):
            found=self.find('illustration')
            if isinstance(found,et.Element) or value:
                self.illustration=Illustration(self, found)
            else:
                return None
        return self.illustration.myvalue(value)
    def save_illustration_to_file(self,url):
        """This copies a file in one location to another;
        no check that this doesn't already exist, or is different!"""
        with open(self.illustrationURI(write_to=True),'wb') as f:
            # log.info("opened new file")
            with open(url,'rb') as u:
                # log.info("opened old file")
                f.write(u.read())
    def formattedform(self,analang,ftype=None,frame=False):
        if not ftype:
            if frame:
                ftype=frame['field']
            else:
                ftype='lc'
        node=self.nodebyftype(ftype) #code or field name
        if node is None:
            log.info(_("No {type} type ({ftypes})").format(type=ftype, ftypes=self.ftypes))
            return None
        return node.formattedbylang(analang,frame)
    def formattedgloss(self,glosslang,ftype=None,frame=False,quoted=False):
        """This outputs a list that can be joined as needed"""
        # log.info("formattedgloss called with glosslang={}, ftype={}, frame={}, "
        #         "quoted={}"
        #         "".format(glosslang,ftype,frame,quoted))
        if glosslang not in self.glosses:
            return [_("No {lang} gloss found!").format(lang=glosslang)]
        if frame and glosslang not in frame:
            return [_("No {lang} field in frame!").format(lang=glosslang)]
        if not ftype:
            if frame:
                ftype=frame['field']
            else:
                ftype='lc'
        t=[]
        for gloss in self.glosses[glosslang]: #unlist each gloss for one lang
            # log.info("gloss forms starting: {}".format(t))
            # log.info("gloss: {} ({})".format(gloss.textvalue(),glosslang))
            g=gloss.textvalue()
            if ftype:
                if ftype == 'imp':
                    g+='!'
                elif ftype != 'lc':
                    g+=' ('+ftype+')'
            if frame:
                # log.info("gloss form to sub: {}".format(g))
                g=rx.framerx.sub(g,frame[glosslang])
                # log.info("gloss form subbed: {}".format(g))
            if quoted:
                g=quote(g)
                # log.info("gloss form quoted: {}".format(g))
            t.append(g)
            # log.info("gloss forms formatted: {}".format(t))
        # log.info("gloss forms returned: {}".format(t))
        return t
    def formatteddictbylang(self,analang,glosslangs,ftype=None,frame=None):
        if frame and ftype and not self.same_form(frame['field'],ftype):
            val_ff = frame['field']
            log.error(_("ftype mismatch! ({val}/{type})").format(val=val_ff, type=ftype))
            return
        elif frame and not ftype:
            ftype=frame['field']
        log.info(_("Found glosses {glosses}").format(glosses=self.glosses))
        log.info(_("asked for glosslangs {langs}").format(langs=glosslangs))
        log.info(_("looking for langs {langs}").format(langs=[i for i in glosslangs if i in self.glosses]))
        d={lang:', '.join(self.formattedgloss(lang,ftype,frame,quoted=True))
            for lang in [i for i in glosslangs if i in self.glosses]}
        #don't overwrite gloss in analang, if both there:
        node=self.nodebyftype(ftype)
        if node is None: #this sense has no such form: nothing to show for it
            return d
        d[node.langftypecode(analang)]=self.formattedform(analang,ftype,frame)
        return d
    def formattedexample(self,analang,glosslangs,loc,showtonegroup=False):
        if loc in self.examples:
            return self.examples[loc].formatted(analang,glosslangs,
                                                showtonegroup)
    def formatted(self,analang,glosslangs,ftype=0,frame=0): #,showtonegroup=0):
        """This uses frame definition, not name"""
        """As a format of the sense, there should be no tonegroup to show"""
        if frame and ftype and not self.same_form(frame['field'],ftype):
            val_ff = frame['field']
            log.error(_("ftype mismatch! ({val}/{type})").format(val=val_ff, type=ftype))
            return
        elif frame and not ftype:
            ftype=frame['field']
        l=[]
        glosses=[]
        # log.info("frame: {}".format(frame))
        # log.info("1 forms: {}".format(l))
        t=self.formattedform(analang,ftype,frame)
        l.append(t)
        if not self.glosses:
            # No glosses at all (a text word, say: heard, not glossed): the form
            # is all there is, not a missing-gloss problem to report.
            return t
        # l.append(t+':') this or the above
        l.append('—') #this is just a visual break between the form and glosses
        # l.append(' ')
        # log.info("2 forms: {}".format(l))
        for lang in [i for i in glosslangs if i in self.glosses if not frame or i in frame]:
            glosses+=self.formattedgloss(lang,ftype,frame,quoted=True) # list
        if glosses:
            l+=glosses
        else:
            txt=(f"Asked for glosslangs {glosslangs}, "
                f"found glosses for {list(self.glosses)}")
            if frame:
                txt+=f" and frame translations for {list(frame)}"
            log.info(txt)
            l+=[_("{langs} gloss languages not in frame!").format(langs=' & '.join(glosslangs))]
        # log.info("Returning forms: {}".format(l))
        return ' '.join([i for i in l if i]) #put it all together
    def unformatted(self,analang,glosslangs,ftype=0): #,showtonegroup=0):
        """This uses frame definition, not name"""
        """As a format of the sense, there should be no tonegroup to show"""
        if not ftype:
            ftype='lc'
        l=[]
        t=self.ftypes[ftype].textvaluebylang(analang)
        l.append(t)
        for lang in [i for i in glosslangs if i in self.glosses]:
            l+=[rx.noparens(i).strip() for i in
                 self.formattedgloss(lang,ftype,quoted=False)] #always a list
        return ' '.join([i for i in l if i]) #put it all together
    def rmverificationvalue(self,profile,ftype,value):
        #This treats value as a list object, wrapped by verificationtextvalue
        v=self.verificationtextvalue(profile,ftype)
        try:
            v.remove(value)
        except ValueError:
            # THE NORMAL CASE, and the old line reported it as a suspected
            # fault: "tried to remove what wasn't there? (list.remove(x): x not
            # in list)", at INFO, once per sense. Kent saw six in a row beside
            # six "Field removal succeeded!" lines and read the pair as the two
            # stores disagreeing (2026-09-03).
            #   They are not the same store. categories.removeitemfromgroup
            # clears the GROUP ANNOTATION — that is the "succeeded" line — while
            # this clears a VERIFICATION CODE. A word the user is removing from
            # a group is usually one that was never verified INTO it, so there
            # is no code to remove and nothing has gone wrong. Say that, at a
            # level that does not draw the eye.
            log.log(2,"no %r to remove from the %s %s verification list "
                    "(it was never verified into it)",value,profile,ftype)
            return
        except Exception as e:
            # A real failure — a missing/None list, not an absent member. The
            # old blanket `except Exception` gave this the same soothing
            # question-mark message as the no-op above.
            log.error("could not remove %r from the %s %s verification list: "
                    "%s",value,profile,ftype,e)
            return
        self.verificationtextvalue(profile,ftype,value=v) #remove on []
    def rmverificationnode(self,profile,ftype):
        key=self.verificationkey(profile,ftype)
        # log.info(f"Removing {key} verification from {self}")
        self.remove(self.fields[key])
        del self.fields[key]
    PRIMITIVE_VPROFILE='__primitive__' #internal sentinel: route to the profile-
                #INDEPENDENT '<ftype> primitive verification' field. The syllable-
                #prep primitives (#C/C#/syls) CONSTRAIN the profile (the user's
                #sort determines it), so their verification can't be keyed by it
                #(nor by ps).
    POOL_VPROFILE='__pool__' #internal sentinel: route to the profile-INDEPENDENT
                #'<ftype> pool verification' field (location codes '#C=p', 'C#=t',
                #'V2#C=e' …; backend/core/locations.py, Kent 2026-12-03/04).
    PRIMITIVE_INITIAL='#_' #syllable-prep primitives (Kent 2026-12-04: the key says
    PRIMITIVE_FINAL='_#'   #WHERE, the value C/V says WHAT; '#C', 'C#', '#V', 'V#'
                           #are the segments' own groups now). Were '#C' and 'C#'.
    def verificationkey(self,profile,ftype):
        if ftype in ['alphabet', 'alpha']:
            return f'{ftype} verification'
        elif profile == self.PRIMITIVE_VPROFILE:
            return f'{ftype} primitive verification'
        elif profile == self.POOL_VPROFILE:
            return f'{ftype} pool verification'
        else:
            return f'{profile} {ftype} verification'
    @staticmethod
    def _pool_locations():
        from backend.core import locations #pure; lazily, so io_put loads alone
        return locations
    def _pool_applies(self,profile,ftype):
        """Does `profile`'s verification share the pool field? A CV profile with a
        located check does. Profile CLASSES ('C1C') do NOT: '<class> <ftype>
        verification' is the σ profile sort's own field; the pool code reads a
        class's words through classverification instead. Sentinels, ad hoc slices
        and the alphabet don't either."""
        if (not profile or ftype in ['alphabet','alpha']
                or profile in (self.PRIMITIVE_VPROFILE,self.POOL_VPROFILE)):
            return False
        L=self._pool_locations()
        return L.reduce(profile) is not None and bool(L.pool_checks(profile))
    def classverification(self,cls,ftype,value=None):
        """A word with NO profile yet, in the edge pools by its class ('C1C'): its
        pool codes for the locations the class settles, as 'loc=group' (the class's
        checks are its locations). With `value` (such a list), store exactly those
        locations from it. Never reads or writes the σ '<class> <ftype>
        verification' field."""
        L=self._pool_locations()
        places=L.class_locations(cls)
        if value is not None:
            stored=self.poolverification(ftype,valid_only=False)
            given={}
            for code in value:
                name,sep,group=str(code).rpartition('=')
                if sep and name in places:
                    given[name]=group
            for loc in places:
                if loc in given:
                    stored[loc]=given[loc]
                else:
                    stored.pop(loc,None)
            self.poolverification(ftype,value=stored)
        pool=self.poolverification(ftype)
        return ['{}={}'.format(l,pool[l]) for l in places if pool.get(l)]
    def primitives(self,ftype):
        """(#_, syls, _#) — the syllable-prep primitives, 'C'/'V', a count, 'C'/'V'."""
        analang=getattr(getattr(self,'db',None),'analang',None)
        if not analang:
            return None,None,None
        av=self.annotationvaluebyftypelang
        return (av(ftype,analang,self.PRIMITIVE_INITIAL),av(ftype,analang,'syls'),
                av(ftype,analang,self.PRIMITIVE_FINAL))
    def _pool_ok(self,ftype):
        initial,_syls,final=self.primitives(ftype)
        L=self._pool_locations()
        return lambda loc: L.edge_ok(loc,initial,final)
    def poolverification(self,ftype,value=None,valid_only=True):
        """{location: group} from the '<ftype> pool verification' field; with `value`
        ({location: group}), store exactly that (empty removes the field). valid_only:
        leave out edge locations the word's primitives no longer give it."""
        if value is not None:
            self._rawverificationtextvalue(self.POOL_VPROFILE,ftype,
                    value=['{}={}'.format(l,g) for l,g in value.items() if g] or [])
        out={}
        legacy=self._pool_locations().LEGACY_APART
        for code in self._rawverificationtextvalue(self.POOL_VPROFILE,ftype):
            name,sep,group=str(code).rpartition('=')
            if name.endswith(legacy):
                # 'V1=V2 apart' → 'V1=V2' (Kent 2026-12-16): the profile says which pool;
                # rewritten in place on load (ProfileAnalyzer.move_pool_verifications)
                name=name[:-len(legacy)]
            if sep and group:
                out[name]=group
        if valid_only:
            ok=self._pool_ok(ftype)
            out={l:g for l,g in out.items() if ok(l)}
        return out
    def prune_pool_verification(self,ftype):
        """Drop pool codes for locations the word no longer has: not in its profile, or
        (with no profile) not in the class its primitives make, or at an edge its
        primitives no longer give (C_1_C → C_1_V: its C# code goes; #C stays). Nothing
        is dropped for a word whose locations can't be told. Returns what went."""
        everything=self.poolverification(ftype,valid_only=False)
        if not everything:
            return []
        initial,syls,final=self.primitives(ftype)
        profile=self.cvprofilevalue(ftype)
        if profile=='Invalid':
            profile=None
        has=self._pool_locations().locations_of_word(profile,initial,final,syls)
        if has is None:
            return []
        gone=['{}={}'.format(l,g) for l,g in everything.items() if l not in has]
        if gone:
            self.poolverification(ftype,value={l:g for l,g in everything.items()
                                                if l in has})
        return gone
    def clear_profile_verification(self,profile,ftype):
        """Empty one profile's OWN verification field, leaving the pool field: pool
        codes stand on where the word's segments are, not on its profile (a profile
        change or 'Not …' keeps every location the word still has)."""
        if self.verificationkey(profile,ftype) in self.fields:
            self._rawverificationtextvalue(profile,ftype,value=[])
    def verificationtextvalue(self,profile,ftype,lang=None,value=None,raw=False):
        """A profile's verification codes ('C1=p', 'V1=V2=a' …), as a list.
        LOCATED CHECKS (every check that sorts a pooled location in this profile) live
        in the word's ONE pool field as location codes, not in the profile's field
        (Kent 2026-12-03/04); this reads them back under the profile's check names,
        and a write sends them there — so callers see one list, as before. raw=True:
        the profile field alone, as stored."""
        if raw or not self._pool_applies(profile,ftype):
            return self._rawverificationtextvalue(profile,ftype,lang=lang,value=value)
        L=self._pool_locations()
        if value is not None:
            keep,pool=L.split_codes(profile,list(value))
            stored=self.poolverification(ftype,valid_only=False)
            for loc in set(L.pool_checks(profile).values()):
                if loc in pool:
                    stored[loc]=pool[loc]
                else:
                    stored.pop(loc,None)
            self.poolverification(ftype,value=stored)
            if keep or self.verificationkey(profile,ftype) in self.fields:
                self._rawverificationtextvalue(profile,ftype,lang=lang,value=keep or [])
        return L.merge_codes(profile,
                    self._rawverificationtextvalue(profile,ftype,lang=lang),
                    self.poolverification(ftype),ok=self._pool_ok(ftype))
    def _rawverificationtextvalue(self,profile,ftype,lang=None,value=None):
        """value here is the list of verification codes, stored as a string.
        Without lang arg, value must be sent as a kwarg.
        The no-lang fieldvalue(key,...) calls below are safe ONLY because every
        verification field (key from verificationkey) is single-form (one
        …-x-py form). If a verification field ever gains a second form-lang, pin
        the lang here — see cvprofilevalue for the trap this avoids."""
        key=self.verificationkey(profile,ftype)
        if key in self.fields: #merge-dupe repair BEFORE any read/write: see
            self.fields[key].consolidate_forms_by_lang() #Field method docstring
        #This is an explicit empty value=[], not the default (None)
        if value == [] and key in self.fields: #i.e., if reduced to nothing
            self.rmverificationnode(profile,ftype) #remove what's there
        #Because of the line above, or other situation with no value or field:
        if not value and key not in self.fields: #if value, add field below
            return [] #return empty list to fill, don't add or remove
        #This is stored as a list in text, so return it to a python list:
        # if value:
        #     log.info(f"setting value {value} ({type(value)})")
        # else:
        #     log.info("getting value")
        if value is None: #don't send str(None)!
            v=self.fieldvalue(key)
        else:
            v=self.fieldvalue(key,value=str(value))
        # log.info(f"Set '{key}' fieldvalue {str(value)} = {v}")
        if v: #fieldvalue returns None on no node
            v=xmlfns.stringtoobject(v) #must come and go to XML as string
            # log.info(f"verificationtextvalue returning {v=} ({type(v)=}; "
            #     f"set {value=})")
            return v
        else:
            # log.info(f"verificationtextvalue returning [] ({v=}; {type(v)=})")
            return []
    def primitiveverification(self,ftype,value=None):
        """Profile- and ps-INDEPENDENT verification codes for the syllable-prep
        primitives (#_/_#/syls), in the '<ftype> primitive verification' field.
        The primitives CONSTRAIN the profile (the user's sort determines it), so
        their confirmation can't be keyed by profile (nor ps). Reuses the standard verification storage so prep
        status is LIFT-durable and reconstructed from it, like the segmental
        checks. Codes look like '#_=C' / '_#=V' / 'syls=2' (Kent 2026-12-04:
        primitives renamed #C→#_, C#→_#; ProfileAnalyzer.migrate_primitive_keys
        rewrites the old '#C=…'/'C#=…' codes on load)."""
        return self.verificationtextvalue(self.PRIMITIVE_VPROFILE,ftype,value=value)
    def getcvverificationkeys(self,ftype):
        profile=self.cvprofilevalue(ftype=ftype)
        if not profile or profile in ['Invalid']:
            # log.info(f"getcvverificationkeys returning w/o profile")
            return {},{} #verificationtextvalue fails on None profile
        counts={c:profile.count(c) for c in profile}
        actual=self.verificationtextvalue(profile,ftype)
        # log.info(f"Checking if {actual} covers {profile} profile.")
        #only split on last '='
        actualkeys={'='.join(i.split('=')[:-1]):i.split('=')[-1] for i in actual}
        # log.info(f"getcvverificationkeys: {self.id=}; {type(self.id)=}")
        # log.info(f"getcvverificationkeys: {counts=}; {type(counts)=}")
        # log.info(f"getcvverificationkeys: {actualkeys=}; {type(actualkeys)=}")
        return counts,actualkeys
    def cvverificationforcheck(self,ftype,check):
        counts,actualkeys=self.getcvverificationkeys(ftype)
        # try:
        # except TypeError:
        #     # print("Missing profile or verication dictionary; skipping")
        #     return
        if check in actualkeys:
            return actualkeys[check]
    def cvverificationdone(self,ftype):
        """This returns True if all segmental checks are finished."""
        counts,actualkeys=self.getcvverificationkeys(ftype)
        if not (counts and actualkeys):
            return
        for c in counts:
            for i in range(counts[c]):
                if not c+str(i+1) in actualkeys.keys():
                    # log.info(f"missing {c+str(i+1)} in {actualkeys} (at least)")
                    return
        # log.info("Looks Good!")
        return True
    def examplesforASRtraining(self):
        for location in self.examples: # each location should be here.
            example=self.examples[location]
            # a span of a longer recording isn't a training file of its own
            if (example.hassoundfile()
                    and not getattr(example,'audiospan',None)):
                # log.info(f"Found soundfile {example.audiofileURL}")
                translation=example.textvaluebylang(self.db.analang)
                if translation:
                    # log.info(f"Ex {self.id}-{location} ready for ASR training")
                    # log.info(f"Found value for transcription in lang {analang}")
                    i=(example.audiofileURL,translation)
                    try:
                        r+=[i]
                    except NameError:  # first item: r not yet defined
                        r=[i]
        try:
            return r
        except (UnboundLocalError,NameError):
            return []
    def lexicalformsforASRtraining(self, no_verify_check=False, check=None):
        for ftype in self.ftypes: #includes pl and imp if there
            i=()
            # a span of a longer recording isn't a training file of its own
            if (self.ftypes[ftype].hassoundfile()
                    and not getattr(self.ftypes[ftype],'audiospan',None)):
                if check:# e.g., V1=?
                    value=self.cvverificationforcheck(ftype,check)
                else: #word form
                    value=self.ftypes[ftype].textvaluebylang(self.db.analang)
                    if not (no_verify_check or self.cvverificationdone(ftype)):
                        value=None
                if value:
                    # log.info(f"{self.id}-{ftype} ready for ASR training"
                    #                 f" (no_verify_check: {no_verify_check}; "
                    #                 f"check: {check})"
                    #             )
                    i=(self.ftypes[ftype].audiofileURL,value)
                    try: #catch each ftype for sense
                        r+=[i]
                    except NameError:  # first item: r not yet defined
                        r=[i]
        try:
            return r
        except (UnboundLocalError,NameError):
            return []
    def annotations_to_update(self,all_forms=False,exclude=None):
        # exclude: optional predicate(annotation_name)->bool; matching keys are
        # dropped from the displayed annotation dict (the stored data is
        # untouched). Used by the alphabet-chart "printed examples" notice to
        # hide the syllable-prep checks (#_/_#/syls and their -slice variants).
        def _annos(form):
            d=form.annotationvaluedict()
            if exclude:
                d={k:v for k,v in d.items() if not exclude(k)}
            return d
        return [f"{self.ftypes[ftype].forms[lang].textvalue()} "
                f"{_annos(self.ftypes[ftype].forms[lang])}"
                for ftype in self.ftypes
                for lang in self.ftypes[ftype].forms
                if lang == self.db.analang
                if all_forms or ftype == 'lc'
                ]
    def __init__(self, parent, node=None, **kwargs):
        self.imgselectiondir=None
        kwargs['tag']='sense'
        Node.__init__(self, parent, node, **kwargs)
        self.entry=parent #make a common reference point for sense/entry
        FieldParent.__init__(self)
        self.get_word_list_n()
        self.sense=self
        self.id=self.get('id')
        self.psvalue() #set if there
        self.pssubclassvalue() #set if there
        """`lx` and `lc` only — LIFT's own tags, which this class can name
        itself.

        `pl` and `imp` are NOT built here and cannot be: they are the app's
        codes for whichever fields a user decided hold plurals and
        imperatives, and this module is not told that at load time. They
        arrive later through `set_ftype`, from the layer that knows the
        setting, on three occasions:
        1. once the field names are settled — stored or guessed
        2. on changing a field name (for all entries)
        3. on creating a new field (for that entry)

        THIS DOCSTRING DESCRIBED THOSE THREE OCCASIONS FOR A LONG TIME AND
        NOTHING PERFORMED THEM. Until 2026-09-29 `ftypes` was assigned here
        and in one other place (`'ph'`), so every ftype-keyed read of a
        second form returned nothing and the promise above was decoration.
        Do not restore it as a promise; `set_ftype` is the mechanism."""
        self.ftypes={'lx': self.entry.lx,
                    'lc': self.entry.lc
                    }
        self.getglosses()
        self.getdefinitions()
        self.getexamples()
        self.getphrase()
        self.getcareful()
        self.image=None #make this booleanable, in any case
        self.illustrationvalue() #set if there
        # log.info([i.textvalue() for i in self.glosses['en']])
        # log.info("Initialized sense for {}".format(self))
class Entry(Node,FieldParent): # what does "object do here?"
    """I have only converted nodes to classes as needed; other items
    have been left alone.
    """
    def getsenses(self):
        self.senses=[Sense(self,i) for i in self if i.tag == 'sense']
        try:
            self.sense=self.senses[0] #for when I really just need one
        except IndexError:
            self.sense=[]
            log.info(_("Removing entry with no senses: {guid}").format(guid=self.guid))
            return 1
    def getlx(self):
        self.lx=Lexeme(self,self.find('lexical-unit'))
        self.checkforsecondchild('lexical-unit')
    def getlc(self):
        self.lc=Citation(self,self.find('citation'))
        self.checkforsecondchild('citation')
    def getph(self):
        v=self.find('pronunciation')
        if v:
            self.ph=Pronunciation(self,v)
        self.checkforsecondchild('pronunciation')
    def lxvalue(self,value=None):
        return self.lx.textvaluebylang(self.db.analang,value)
    def lcvalue(self,value=None):
        return self.lc.textvaluebylang(self.db.analang,value)
    def plvalue(self,ftype,value=None):
        return self.fieldvalue(ftype,self.db.analang,value)
    def impvalue(self,ftype,value=None):
        return self.fieldvalue(ftype,self.db.analang,value)
    def phvalue(self,ftype,lang,value=None):
        try:
            assert self.ph.get('type') == ftype
            log.info(_("phonetic form is correct type ({type})").format(type=ftype))
        except AssertionError:
            log.error(_("Asked for ftype {type}, but found phonetic field which is {val}")
                    .format(type=ftype, val=self.ph.get('type')))
        except AttributeError:
            if value:
                # For now, this just takes the first one. We aren't using this.
                self.ph=Pronunciation(self,self.find('pronunciation'))
                self.ph.getsense()
                for sense in self.senses:
                    sense.ftypes['ph']=self.ph
                # prettyprint(self.imp)
                self.checkforsecondfieldbytype(ftype)
                self.getfields() #needed?
            else:
                return None
        return self.ph.textvaluebylang(lang,value)
    def copy_ph_form_to_lc(self):
        try:
            ph=self.ph.textvaluebylang(lang='wmg')
            self.lc.textvaluebylang(lang='wmg',value=ph)
        except Exception as e:
            log.info(_("Exception: ({error}; guid={guid})").format(error=e, guid=self.guid))
    def copy_ph_form_and_media_to_lc(self):
        try:
            wav=self.ph.find('media').get('href')
            ph=self.ph.textvaluebylang(lang='wmg')
            self.lc.textvaluebylang(lang=self.db.audiolang,value=wav)
            self.lc.textvaluebylang(lang='wmg',value=ph)
        except Exception as e:
            log.info(_("Exception: ({error}; guid={guid})").format(error=e, guid=self.guid))
    def __init__(self, parent, node=None, **kwargs):
        kwargs['tag']='entry'
        self.annotationlang=kwargs.pop('annotationlang','en')
        Node.__init__(self, parent, node, **kwargs)
        self.guid=self.get('guid')
        FieldParent.__init__(self)
        self.entry=self #make a common reference point for sense/entry
        # log.info(f"Entry {self.guid} init {[i for i in self]=}")
        self.getlx()
        self.getlc()
        self.getph()
        r=self.getsenses() #this needs lx and lc already
        if r: #If no senses, stop here
            log.info(_("Stopping here b/c no senses found."))
            return
        for l in ['lx','lc','ph']:
            if hasattr(self,l):
                getattr(self,l).getsense() #this needs senses already
        self.fields.update({
                    'lx':self.lx,
                    'lc':self.lc,
                    })
        if hasattr(self,'ph'):
            self.fields.update({'ph':self.ph})
        self.tone={}
class Language(object):
    def __init__(self, xyz):
        """define consonants and vowels here?regex's belong where?"""
        self.tree=et.parse(lift.languages[xyz]) #this parses the lift file into an entire ElementTree tree, for reading or writing the LIFT file.
        #self.object=Tree(filename)
        self.nodes=self.tree.getroot() #.parsed #This returns the root node of an ElementTree tree (the entire tree as nodes), to edit the XML.
        #self.tree=et.parse(lift)
        #self.parsed=self.tree.getroot()
        self.code=xyz
class Unused():
    def removedups(x): #This removes duplicates from a list
        return list(dict.fromkeys(x))
class LiftURL():
    def get(self,what='node'):
        log.log(4,self.__dict__)
        n=self.base.findall(self.url)
        if n != []:
            log.log(4,_("found: {val} (x{n}), looking for {what}")
                    .format(val=n[:1], n=len(n), what=what))
        what=self.unalias(what)
        if n == [] or what is None or what == 'node':
            return n
        elif what == 'text':
            r=[i.text for i in n]
            log.log(4,r)
            return r
        else:
            r=[i.get(what) for i in n]
            log.log(4,r)
            return r
    def build(self,tag,liftattr=None,myattr=None,attrs=None):
        buildanother=False
        noseparator=False
        # log.info("building {}, @dict:{}, @{}={}, on top of {}".format(tag,
        #                         attrs,liftattr,myattr, self.currentnodename()))
        b=tag
        if attrs is None:
            attrs={liftattr: myattr}
        for attr in attrs:
            if (None not in [attr,attrs[attr]] and attrs[attr] in self.kwargs
                                and self.kwargs[attrs[attr]] is not None):
                b+="[@{}={}]".format(attr,rx.escapeattr(self.kwargs[attrs[attr]]))
        if ((liftattr is None or (liftattr in self.kwargs #no lift attribute
                                and self.kwargs[liftattr] is None))
                and tag == 'text' and myattr in self.kwargs #text value to match
                                        and self.kwargs[myattr] is not None):
            b="[{}={}]".format(tag,rx.escapeattr(self.kwargs[myattr]))
            noseparator=True
            if tag == 'text' and tag in self.targettail:
                buildanother=True #the only way to get text node w/o value
        self.url+=[b]
        if noseparator:
            l=self.url
            self.url=[i for i in l[:len(l)-2]]+[''.join([i for i in l[len(l)-2:]])]
        else:
            self.level['cur']+=1
        self.level[self.getalias(tag)]=self.level['cur']
        log.log(4,_("Path so far: {url}").format(url=self.drafturl()))
        if buildanother:
            self.build(tag)
    def parent(self):
        self.level['cur']-=2 #go up for this and its parent
        self.build("..")
    def entry(self):
        self.build("entry","guid","guid")
        self.bearchildrenof("entry")
    def text(self,value=None):
        self.baselevel()
        self.build("text",myattr=value)
    def form(self,value=None,lang=None,annodict={}):
        self.baselevel()
        #This holds the name of the kwarg key that holds the text value
        self.kwargs['value']=self.kwargs.get(value,None) #location and tonevalue
        if not lang and 'lang' in self.kwargs: #in case not called by parent
            lang='lang' #this is the kwargs key to use
        # log.info("form kwargs: {}, lang={}".format(self.kwargs,lang))
        self.build("form","lang",lang) #OK if lang is None
        if self.kwargs.get('annodict') and not annodict:
            annodict=self.kwargs.pop('annodict')
        if annodict:
            self.annotation(annodict)
        # log.info("Looking for {}".format(self.what))
        if self.kwargs['value'] or self.what == 'text':
            self.text("value")
        # self.bearchildrenof("form")
    def annotation(self,attrs={}):
        self.baselevel()
        if not attrs: #probably should never depend on this
            attrs={'name': 'annotationname'}
        if 'annotationvalue' in self.kwargs:
            attrs['value']='annotationvalue'
        self.build("annotation",attrs=attrs)
    def citation(self):
        self.baselevel()
        self.build("citation")
        if set(['lcannotationname','lcannotationvalue']) & set(self.kwargs):
            attrs={'name': 'lcannotationname'}
            if 'lcannotationvalue' in self.kwargs:
                attrs['value']='lcannotationvalue'
        else:
            attrs={}
        # self.form("lcform","lang",annodict=attrs)
        self.form("lcform","analang",annodict=attrs)
    def lexeme(self):
        self.baselevel()
        self.build("lexical-unit")
        if set(['lxannotationname','lxannotationvalue']) & set(self.kwargs):
            attrs={'name': 'lxannotationname'}
            if 'lxannotationvalue' in self.kwargs:
                attrs['value']='lxannotationvalue'
        else:
            attrs={}
        # self.form("lxform","lang",annodict=attrs)
        self.form("lxform","analang",annodict=attrs)
    def pronunciation(self):
        self.baselevel()
        self.build("pronunciation")
        self.kwargs['ftype']='location'
        attrs={"name":"ftype",'value':'location'}
        self.trait(attrs=attrs)
        self.form("pronunciation",'analang')
    def trait(self,attrs={}):
        self.baselevel()
        self.build("trait",attrs=attrs)
    def sense(self):
        self.baselevel()
        self.build("sense","id","senseid")
        self.bearchildrenof("sense")
    def ps(self):
        self.baselevel()
        self.build("grammatical-info","value","ps")
        self.bearchildrenof("ps")
    def pssubclass(self):
        """<trait name='{ps}-infl-class' value='{pssubclass}'"""
        log.log(4,_("Kwargs: {kwargs}").format(kwargs=self.kwargs))
        self.kwargs['pssubclassname']='{}-infl-class'.format(self.kwargs['ps'])
        attrs={'name': 'pssubclassname'}
        if 'pssubclass' in self.kwargs:
            self.kwargs['pssubclassvalue']='pssubclass'
            attrs['value']='pssubclassvalue'
        log.log(4,_("Attrs: {attrs}").format(attrs=attrs))
        self.trait(attrs)
    def gloss(self):
        self.baselevel()
        self.build("gloss","lang","glosslang")
        if 'gloss' in self.kwargs and self.kwargs['gloss']:
            self.text("gloss")
    def definition(self):
        self.baselevel()
        self.build("definition")
        self.form("definition","glosslang")
    def example(self):
        self.baselevel()
        self.build("example")
        self.maybeshow('form')
        self.maybeshow('translation')
        self.maybeshow('locationfield')
        self.maybeshow('tonefield')
    def translation(self):
        self.baselevel()
        self.kwargs['ftype']='Frame translation'
        self.kwargs['formtext']='translationvalue'
        self.build("translation","type","ftype")
        # self.form("translationvalue",'glosslang')
    def field(self):
        self.baselevel()
        self.build("field","type","ftype")
        # log.info("kwargs: {}".format(self.kwargs))
        if 'ftype' in self.kwargs:
            ftype=self.kwargs['ftype']
            if set([ftype+'annotationname',ftype+'annotationvalue']) & set(self.kwargs):
                attrs={'name': ftype+'annotationname'}
                if ftype+'annotationvalue' in self.kwargs:
                    attrs['value']=ftype+'annotationvalue'
            else:
                attrs={}
        elif 'lang' in self.kwargs:
                self.form(lang='lang')
        else:
            log.error(_("You asked for a field, without specifying ftype or "
                        "lang; not adding form fields."))
            return
        #This was causing duplicate form nodes for locationfield
        # self.form(ftype+"form","analang",annodict=attrs)
    def locationfield(self):
        self.baselevel()
        self.kwargs['ftype']='location'
        self.kwargs['formtext']='location'
        self.field()
        #This was causing duplicate form nodes
        #But not a needed one for 'example'
        self.form("location",'glosslang')
    def toneUFfield(self):
        self.baselevel()
        self.kwargs['ftype']='tone'
        """I assume we will never use sense/tonefield and example/tonefield
        in the same url..."""
        self.level['toneUFfield']=self.level['cur']+1 #so this won't repeat
        self.field()
        if 'toneUFvalue' in self.kwargs:
            self.kwargs['formtext']='toneUFvalue'
            self.form("toneUFvalue",'glosslang')
            self.kwargs['formtext']=None
        else: #don't force a text node with no text value
            self.kwargs['formtext']=None
            self.form(lang='glosslang')
    def tonefield(self):
        # log.info("Making tone field")
        self.baselevel()
        self.kwargs['ftype']='tone'
        self.level['tonefield']=self.level['cur']+1 #so this won't repeat
        self.field()
        if 'tonevalue' in self.kwargs:
            self.kwargs['formtext']='tonevalue'
            self.form("tonevalue",'glosslang')
            self.kwargs['formtext']=None
        else: #don't force a text node with no text value
            self.kwargs['formtext']=None
            self.form(lang='glosslang')
    def cawlfield(self):
        log.log(4,_("Making CAWL field"))
        self.baselevel()
        self.kwargs['ftype']='SILCAWL'
        self.level['cawlfield']=self.level['cur']+1 #so this won't repeat
        self.field()
        if 'cawlvalue' in self.kwargs:
            self.kwargs['formtext']='cawlvalue'
            self.form("cawlvalue",'glosslang')
            self.kwargs['formtext']=None
        else: #don't force a text node with no text value
            self.kwargs['formtext']=None
            self.form(lang='glosslang')
    def morphtype(self,attrs={}):
        self.kwargs['morphtypename']='morph-type'
        if 'morphtype' in self.kwargs: #This is needed
            attrs={'name':"morphtypename",'value':'morphtype'}
            self.trait(attrs) # <trait name="morph-type" value="stem" />
    def illustration(self):
        # log.info("Making illustration")
        self.baselevel()
        self.build("illustration")
    def attrdonothing(self):
        pass
    def maybeshow(self,nodename,parent=None):
        # for arg in args:
        #     log.info("maybeshow arg: {}".format(arg))
        if self.shouldshow(nodename): #We need it for a child to show, etc
            self.show(nodename,parent)
    def show(self,nodename,parent=None): #call this directly if you know you want it
        if nodename == 'form': #args:value,lang
            if parent is None:
                log.error(_("Sorry, I can’t tell what form to pass to this field;"
                            "\nWhat is its parent?"))
                return
            else:
                args=self.formargsbyparent(parent)
        elif nodename == 'text': #args:value,lang
            args=['formtext'] #This needs to be smarter; different kinds of formtext
        else:
            args=list()
        for arg in args:
            log.log(4,_("show arg: {arg}").format(arg=arg))
        if len(args) == 0:
            getattr(self,nodename)()
        else:
            getattr(self,nodename)(*args)
    def formargsbyparent(self,parent):
        args=list()
        if parent in ['gloss', 'definition','translation']:
            args.append(parent)
            args.append('glosslang')
        if parent in ['lexeme', 'citation', 'example']:
            if parent == 'example':
                if 'audiolang' not in self.kwargs:
                    args.append('exampleform')
                else:
                    args.append('exampleaudio')
                    args.append('analang')
                    return args
            else:
                args.append(parent)
            args.append('analang')
        return args
    def lift(self):
        raise RuntimeError(_("LiftURL is trying to make a lift node; this "
                "should never happen"))
    def bearchildrenof(self,parent):
        # log.info("bearing children of {} ({})".format(parent,
        #                                                 self.children[parent]))
        for i in self.children[parent]:
            # log.info("bearchildrenof i: {}".format(i))
            self.maybeshow(i,parent)
    def levelup(self,target):
        while self.level.get(target,self.level['cur']+1) < self.level['cur']:
            self.parent()
    def baselevel(self):
        # log.info("baselevel for {}".format(self.callerfn()))
        # log.info("@{}".format(self.url))
        parents=self.parentsof(self.callerfn())
        for target in parents: #self.levelsokfor[self.callerfn()]: #targets: #targets should be ordered, with best first
            target=target.split('/')[-1] #.split('[')[0] #just the last level tag
            # log.info("tag of target: {}".format(target))
            if target in self.level and self.level[target] == self.level['cur']:
                # log.info("level of target: {}".format(self.level[target]))
                # log.info("current level: {}".format(self.level['cur']))
                # log.info("levels: {}".format(self.level))
                return #if we're on an acceptable level, just stop
            elif target in self.level:
                # log.info("level of target (2): {}".format(self.level[target]))
                # log.info("current level: {}".format(self.level['cur']))
                self.levelup(target)
                return
            elif parents.index(target) < len(parents)-1:
                # log.info("level {} not in {}; checking the next one...".format(
                #                                             target,self.level))
                continue
            else:
                val_url = self.drafturl()
                log.error(_("last level {target} (of {parents}) not in {level}; this is a problem!")
                        .format(target=target, parents=parents, level=self.level))
                log.error(_("this is where we’re at: {kwargs}\n  {url}")
                        .format(kwargs=self.kwargs, url=val_url))
                raise RuntimeError(_("last level {target} (of {parents}) not in {level}")
                        .format(target=target, parents=parents, level=self.level))
    def maybeshowtarget(self,parent):
        # parent here is a node ancestor to the current origin, which may
        # or may not be an ancestor of targethead. If it is, show it.
        f=self.getfamilyof(parent,x=[])
        log.log(4,_("Maybeshowtarget: {parent} (family: {family})").format(parent=parent, family=f))
        if self.targethead in f:
            if parent in self.level:
                log.log(4,_("Maybeshowtarget: leveling up to {parent}").format(parent=parent))
                self.levelup(parent)
            else:
                log.log(4,_("Maybeshowtarget: showing {parent}").format(parent=parent))
                self.show(parent)
            self.showtargetinhighestdecendance(parent)
            return True
    def showtargetinlowestancestry(self,nodename):
        log.log(4,_("Running showtargetinlowestancestry for {head}/{tail} on {node}")
                .format(head=self.targethead, tail=self.targettail, node=nodename))
        #If were still empty at this point, just do the target if we can
        if nodename == [] and self.targethead in self.children[self.basename]:
            self.show(self.targethead)
            return
        gen=nodename
        g=1
        r=giveup=False
        while not r and giveup is False:
            log.log(4,_("Trying generation {g}").format(g=g))
            gen=self.parentsof(gen)
            for p in gen:
                r=self.maybeshowtarget(p)
                if r:
                    break
            g+=1
            if g>10:
                giveup=True
        if giveup is True:
            log.error(_("Hey, I’ve looked back {g} generations, and I don’t see "
                    "an ancestor of {head} (target) which is also an ancestor of "
                    "{node} (current node).").format(g=g, head=self.targethead, node=nodename))
    def showtargetinhighestdecendance(self,nodename):
        log.log(4,_("Running showtargetinhighestdecendance for {head} on {node}")
                .format(head=self.targethead, node=nodename))
        if nodename in self.children:
            children=self.children[nodename]
        else:
            log.log(4,_("Node {node} has no children, so not looking further for "
                        "descendance.").format(node=nodename))
            return
        grandchildren=[i for child in children
                                if child in self.children
                                for i in self.children[child]
                                    ]
        greatgrandchildren=[i for child in children
                                if child in self.children
                                for grandchild in self.children[child]
                                    if grandchild in self.children
                                    for i in self.children[grandchild]
                                    ]
        gggrandchildren=[i for child in children
                                if child in self.children
                                for grandchild in self.children[child]
                                    if grandchild in self.children
                                    for ggrandchild in self.children[grandchild]
                                        if ggrandchild in self.children
                                        for i in self.children[ggrandchild]
                                    ]
        log.log(4,_("Looking for {head} in children of {node}: {children}")
                .format(head=self.targethead, node=nodename, children=children))
        log.log(4,_("Grandchildren of {node}: {grandchildren}")
                .format(node=nodename, grandchildren=grandchildren))
        log.log(4,_("Greatgrandchildren of {node}: {greatgrandchildren}")
                .format(node=nodename, greatgrandchildren=greatgrandchildren))
        if self.targethead in children:
            log.log(4,_("Showing ‘{head}’, child of {node}")
                    .format(head=self.targethead, node=nodename))
            self.show(self.targethead,nodename)
        elif self.targethead in grandchildren:
            log.log(4,_("Found target ({head}) in grandchildren of {node}: {grandchildren}")
                    .format(head=self.targethead, node=nodename, grandchildren=grandchildren))
            for c in children:
                if c in self.children and self.targethead in self.children[c]:
                    log.log(4,_("Showing ‘{c}’, nearest ancenstor").format(c=c))
                    self.show(c,nodename) #others will get picked up below
                    self.showtargetinhighestdecendance(c)
        elif self.targethead in greatgrandchildren:
            log.log(4,_("Found target ({head}) in gr8grandchildren of {node}: {grandchildren}")
                    .format(head=self.targethead, node=nodename, grandchildren=greatgrandchildren))
            for c in children:
                for cc in grandchildren:
                    if cc in self.children and self.targethead in self.children[cc]:
                        log.log(4,_("Showing ‘{c}’, nearest ancenstor").format(c=c))
                        self.show(c,nodename) #others will get picked up below
                        self.showtargetinhighestdecendance(c)
        elif self.targethead in gggrandchildren:
            log.log(4,_("Found target ({head}) in gggrandchildren of {node}: {grandchildren}")
                    .format(head=self.targethead, node=nodename, grandchildren=gggrandchildren))
            for c in children:
                for cc in grandchildren:
                    for ccc in greatgrandchildren:
                        if ccc in self.children and self.targethead in self.children[ccc]:
                            log.log(4,_("Showing ‘{c}’, nearest ancenstor").format(c=c))
                            self.show(c,nodename) #others will get picked up below
                            self.showtargetinhighestdecendance(c)
        else:
            log.error(_("Target not found in children, grandchildren, or "
                        "greatgrandchildren!"))
    def nodesatlevel(self,levelname='cur'):
        if levelname not in self.level:
            return []
        cur=[x for x,y in self.level.items() if y == self.level[levelname]
                and x != levelname] #obviously not that one...
        cur.reverse()
        return cur
    def parsetargetlineage(self):
        if '/' in self.target: #if target lineage is given
            self.targetbits=self.target.split('/')
            log.log(4,_("{target} : {bits}").format(target=self.target, bits=self.targetbits))
            self.targethead=self.targetbits[0]
            self.targettail=self.targetbits[1:]
        else:
            self.targethead=self.target
            self.targetbits=[self.targethead,]
            self.targettail=[]
        if 'form' in self.targethead and 'form' not in self.children[
                                                self.getalias(self.basename)]:
            log.error(_("Looking for {head} as the head of a target is going to "
            "cause problems, as it appears in too many places, and is likely "
            "to not give the desired results. Fix this, and try again. (whole "
            "target: {target})").format(head=self.targethead, target=self.target))
            raise ValueError(_("Ambiguous target head {head}; it appears in too "
                "many places").format(head=self.targethead))
    def tagonly(self,nodename):
        return nodename.split('[')[0]
    def currentnodename(self):
        last=self.url[-1:]
        if last:
            n=self.tagonly(last[0])
            return self.getalias(n)
    def unalias(self,nodename):
        """This returns the names used in the LIFT URL"""
        return self.alias.get(nodename,nodename)
    def getalias(self,nodename):
        """This returns the names I typically use"""
        if nodename in self.alias.values():
            for k in self.alias:
                if self.alias[k] == nodename:
                    return k
        return nodename #else
    def rebase(self,rebase):
        """This just changes the node set from which the url draws.
        because different bases (within the whole lift file) would result in
        the same URL, but not the same data, we need to tell this object which
        base (e.g. which example) to take data from. This method should *not*
        change type of base (e.g. from example to sense); that is for retarget.
        """
        self.base=rebase
    def retarget(self,target):
        self.url=[self.url]
        self.target=target
        self.parsetargetlineage()
        self.maketarget()
        self.makeurl()
    def maketarget(self):
        """start by breaking up target, if expressed as lineage. This is needed
        to target form, with example/form distinct from example/field/form.
        Without target='example/form', target form will always find field/form,
        even if field has a sibling form (as it typically would) under example.
        Once the level of the lineage head is decided, the rest of the lineage
        is added."""
        # Now operate on the head of the target lineage
        # log.info("URL (before {} target): {}".format(self.target,self.drafturl()))
        if self.getalias(self.targethead) not in self.level: #If the target hasn't been made yet.
            # log.info(self.url)
            i=self.currentnodename()
            # log.info("URL base: {}; i: {}".format(self.basename,i))
            if i is None: #if it is, skip down in any case.
                i=self.basename
            # log.info("URL bit list: {}; i: {}".format(self.url,i))
            if type(i) == list:
                i=i[0] #This should be a string
            f=self.getfamilyof(i,x=[])
            # log.info("Target: {}; {} family: {}".format(self.targethead,i,f))
            if self.targethead in f:
                self.showtargetinhighestdecendance(i) #should get targethead
                    # return #only do this for the first you find (last placed).
            else:#Continue here if target not a current level node decendent:
                self.showtargetinlowestancestry(i)
            # Either way, we finish by making the target tail, and leveling up.
        if self.targettail is not None:
            # log.info("Adding targettail {} to url: {}".format(self.targettail,
            #                                                 self.drafturl()))
            for b in self.targettail:
                # log.info("Adding targetbit {} to url: {}".format(b,self.drafturl()))
                n=self.targetbits.index(b)
                bp=self.tagonly(self.targetbits[n-1]) #.split('[')[0]#just the node, not attrs
                afterbp=self.drafturl().split(self.unalias(bp))
                # log.info("b: {}; bp: {}; afterbp: {}".format(b,bp,afterbp))
                # log.info("showing target element {}: {} (of {})".format(n,b,bp))
                if (len(afterbp) <=1 #nothing after parent
                        or self.unalias(b) not in afterbp[-1] #this item not after parent
                        or (b in self.level and
                            bp in self.level and
                            self.level[b]!=self.level[bp]+1)): #this not child of parent
                    # log.info("showing target element {}: {} (of {})".format(n,b,bp))
                    self.levelup(bp)
                    self.show(b,parent=bp)
        self.levelup(self.targetbits[-1])#leave last in target, whatever else
    def drafturl(self):
        return '/'.join(self.url)
    def makeurl(self):
        self.url='/'.join(self.url)
    def printurl(self):
        print(self.url)
    def usage(self):
        log.info(_("Basic usage of this class includes the following kwargs:\n"
                "\tbase: node from which we are pulling (should be supplied)\n"
                "\ttarget: node we are looking for\n"
                "\tget: thing we want: node (default)/‘text’/attribute name\n"
                "Below here implies an entry node:\n"
                "\tguid: id used to identify a lift entry\n"
                "\tlxform: form to find in lexeme form fields\n"
                "\tlcform: form to find in citation form fields\n"
                "\tmorphtype: type of morpheme (stem, affix, etc)\n"
                "\tpronunciation: form to find in pronunciation form fields\n"
                "Below here implies a sense node:\n"
                "\tsenseid: id used to identify a lift sense\n"
                "\tdefinition: definition of sense\n"
                "\tgloss: gloss (one word definition) of sense\n"
                "Below here implies an example node:\n"
                "\ttranslation: Translation of example forms\n"
                "\ttonevalue: value of an example tone group (from sorting)\n"))
    def shouldshow(self,node):
        # This fn is not called by showtargetinhighestgeneration or maketarget
        if node in self.level:
            return False
        elif node == self.targethead: #do this later
            return False
        c=self.getfamilyof(node,x=[])
        if self.attrneeds(node,c):
            # log.info("attrneeds {}; {}".format(node,c))
            return True
        elif self.kwargsneeds(node,c):
            # log.info("kwargsneeds {}; {}".format(node,c))
            return True
        elif self.pathneeds(node,c):
            # log.info("pathneeds {}; {}".format(node,c))
            return True
        else:
            return False
    def getfamilyof(self,node,x):
        # log.info("running kwargshaschildrenof.gen on '{}'".format(node))
        if type(node) is str:
            node=[node]
        for i in node:
            if i not in x:
                # log.info("running kwargshaschildrenof.gen on '{}'".format(i))
                ii=self.children.get(i)
                # log.info("Found '{}' this time!".format(ii))
                if ii and ii not in x:
                    x=self.getfamilyof(ii,x)
                    x+=ii
        return x
    def pathneeds(self,node,children):
        path=self.path
        # log.info("Path: {}; children: {}".format(path,children))
        if node in path and node not in self.level:
            # log.info("Parent ({}) in path: {}".format(node,path))
            return True
        if children != []:
            childreninpath=set(children) & set(path)
            if childreninpath != set():
                pathnotdone=childreninpath-set(self.level)
                if pathnotdone != set():
                    if not pathnotdone-set(['annotation']) and ( #only anno...
                                    node not in ['form','annotation']
                                                         ):
                        return #otherwise this brings in way too much
                    # log.info("Found descendant of {} in path, which isn't "
                    #     "already there: {}".format(node, pathnotdone))
                    return True
        return False
    def attrneeds(self,node,children):
        nodes=[node]+children
        # log.info("looking for attr(s) of {} in {}".format(nodes,self.attrs))
        # log.info("Building on url {}".format(self.drafturl()))
        for n in nodes:
            if n in self.attrs and not (n in self.path or n in self.target):
                # log.info("looking for attr(s) of {} in {}".format(n,self.attrs))
                if n == 'annotation' and node not in ['form','annotation']:
                    return #otherwise this brings in way too much
                common=set(self.attrs[n])&set(list(self.kwargs)+[self.what])
                if common != set():
                    # log.info("Found attr(s) {} requiring {}".format(common,n))
                    return True
            # elif n in self.path or n in self.target:
            #     log.info("found {} in path or target; skipping kwarg check.".format(n))
            # else:
            #     log.info("{} not found in {}".format(n,self.attrs.keys()))
        return False
    def kwargsneeds(self,node,children):
        if node in self.kwargs:
            # log.info("Parent ({}) in kwargs: {}".format(node,self.kwargs))
            return True
        elif children != []:
            for child in children:
                if child in self.path or child in self.target:
                    # log.info("found {} in path or target; skipping kwarg check.".format(child))
                    return
            # log.info("Looking for descendants of {} ({}) in kwargs: {}".format(
            #                                     node,children,self.kwargs))
            childreninkwargs=set(children) & set(self.kwargs)
            if childreninkwargs != set():
                # log.info("Found descendants of {} in kwargs: {}".format(node,
                #                                             childreninkwargs))
                pathnotdone=childreninkwargs-set(self.level)
                if pathnotdone != set():
                    # log.info("Found descendants of {} in kwargs, which aren't "
                    #                 "already there: ".format(node,pathnotdone))
                    return True
        return False
    def callerfn(self):
        return sys._getframe(2).f_code.co_name #2 gens since this is a fn, too
    def parentsof(self,nodenames):
        # log.info("children: {}".format(self.children.items()))
        # log.info("key pair: {}".format(
        #         ' '.join([str(x) for x in self.children.items()
        #                             if nodenames in x[1]])))
        p=[]
        if type(nodenames) != list:
            nodenames=[nodenames]
        for nodename in nodenames:
            i=[x for x,y in self.children.items() if nodename in y]
            i.reverse()
            p+=i
        plist=list(dict.fromkeys(p))
        # log.info("parents of {}: {}".format(nodenames,plist))
        return plist
    def setattrsofnodes(self):
        """These are atttributes we ask for, which require the field. This
        should not be used for an attribute that requires either of two fields
        (like glosslang, which doesn't require both gloss *and* definition)"""
        self.attrs={}
        self.attrs['entry']=['guid']
        self.attrs['morphtype']=['morphtype']
        self.attrs['sense']=['senseid']
        self.attrs['pssubclass']=['pssubclass']
        self.attrs['tonefield']=['tonevalue']
        self.attrs['toneUFfield']=['toneUFvalue']
        self.attrs['locationfield']=['location']
        self.attrs['cawlfield']=['fvalue']
        self.attrs['annotation']=['annotationname','annotationvalue']
        self.attrs['citation']=['lcannotationname','lcannotationvalue']
        self.attrs['lexeme']=['lxannotationname','lxannotationvalue']
        # glosslang may be asking for a definition...
        # self.attrs['gloss']=['glosslang'] #do I want this?
    def setchildren(self):
        """These are the kwargs that imply a field. field names also added to
        ensure that depenents get picked up.
        """
        # use self.alias.get(tag,tag) where needed!
        self.children={}
        self.children['lift']=['entry']
        self.children['entry']=['lexeme','morphtype','pronunciation','sense',
                                'field',
                                'citation','trait']
        self.children['sense']=['ps','definition','gloss','illustration',
                                'example','toneUFfield','cawlfield','field'
                                            ]
        self.children['ps']=['pssubclass','trait']
        self.children['example']=['form','translation','locationfield',
                                            'tonefield','field']
        self.children['field']=['form']
        self.children['lexeme']=['form']
        self.children['definition']=['form']
        self.children['citation']=['form']
        self.children['form']=['text','annotation']
        self.children['gloss']=['text']
        self.children['pronunciation']=['field','trait','form']
        self.children['translation']=['form']
    def setaliases(self):
        self.alias={}
        self.alias['lexeme']='lexical-unit'
        self.alias['morphtype']="trait[@name='morph-type']"
        self.alias['senseid']='id'
        self.alias['ps']='grammatical-info'
        if 'ps' in self.kwargs: #this isn't used without ps
            self.alias['pssubclass']="trait[@name='{}-infl-class']".format(
                                                            self.kwargs['ps'])
        self.alias['fieldtype']='ftype'
        self.alias['toneUFfield']="field[@type='tone']"
        self.alias['tonefield']="field[@type='tone']"
        self.alias['locationfield']="field[@type='location']"
    def __init__(self, *args,**kwargs):
        self.base=kwargs['base']
        self.kwargs=kwargs
        self.setaliases()
        # log.info("init kwargs: {}".format(self.kwargs))
        basename=self.basename=self.getalias(self.base.tag)
        super(LiftURL, self).__init__()
        target=self.target=self.kwargs.pop('target','entry') # what do we want?
        self.setchildren()
        self.parsetargetlineage()
        self.what=self.kwargs.pop('what','node') #This should always be there
        self.path=kwargs.pop('path',[])
        self.url=[]
        self.level={'cur':0,basename:0}
        self.guid=self.senseid=self.attrdonothing
        self.setattrsofnodes()
        self.bearchildrenof(basename)
        log.log(4,_("Making Target now."))
        self.maketarget()
        self.makeurl()
        log.log(4,_("Final URL: {url}").format(url=self.url))
        # self.printurl()
"""Functions I'm using, but not in a class"""
def copy_lc_to_new_lift_gloss(lift_w_lc,lift_target,analang='ln-CD'):
    if type(lift_w_lc) is str:
        l_w_lc=LiftXML(lift_w_lc)
    elif type(lift_w_lc) is LiftXML:
        l_w_lc=lift_w_lc
    l_target=LiftXML(lift_target)
    # This is a copy operation, leaving lc in place
    count=0
    cawls=[]
    for e in l_w_lc.entries:
        lc=e.lc.textvaluebylang(analang)
        if not lc:
            continue
        cawln=e.sense.word_list_n #renamed from `cawln`
        for s_target in [i for i in l_target.senses if i.word_list_n == cawln]:
            try:
                assert s_target.glosses[analang][0].textvalue() == lc
                s_target.glosses[analang][0].textvalue(lc)
            except AssertionError:
                g=Gloss(s_target,lang=analang)
                s_target.glosses[analang].append(g)
                g.textvalue(lc)
            except KeyError:
                g=Gloss(s_target,lang=analang)
                s_target.glosses[analang]=[g]
                g.textvalue(lc)
            if len(s_target.glosses[analang])>1:
                # index=len(s_target.glosses[analang])-1
                for i in range(len(s_target.glosses[analang])-1,0,-1):
                    # for i in s_target.glosses[analang][1:]:
                    print(f"looking at number {i}")
                    try:
                        assert s_target.glosses[analang][i].textvalue() == lc, f"{s_target.glosses[analang][i].textvalue()} != {lc}!"
                        s_target.remove(s_target.glosses[analang][i])
                        del s_target.glosses[analang][i]
                    except AssertionError as e:
                        log.info(e)
            cawls.append(cawln)
            count+=1
    log.info(f"Copied these CAWL lines: {cawls}")
    log.info(f"Copied {count} glosses to {lift_target}")
    log.info(f"Copied {len(set(cawls))} cawls to {lift_target}")
    l_target.write()
def pylanglegacy(analang):
     return 'py-'+analang
def pylanglegacy2(analang):
     return analang+'-py'
def pylang(analang):
     return analang+'-x-py'
def profilelang(analang,machine=False): #Machine for script compatability
     # machine=True → the analyzed/computed profile form (…-x-cvprofile_MT),
     # mirroring tonelangname/phoneticlangname (lift.py ~146-170). The plain form
     # (machine=False) is the user-confirmed profile = the data/sorting result.
     bits=[analang+'-x-cvprofile']
     if machine:
         bits+=[langtags.machine_transcription_code]
     return ''.join(bits)
def quote(x):
    return "‘"+str(x)+"’"
def _clean_norm_text(el):
    """The element's OWN direct text — usually just inter-tag whitespace in
    LIFT. Used only for the deep signature; for meaningful content see
    _clean_content."""
    return (el.text or '').strip()
def _clean_content(el):
    """Meaningful LIFT text: the <text> child's content (form, gloss, field, …),
    NOT el.text. LIFT stores content in a <text> CHILD, so el.text is whitespace
    — testing it treated every form/gloss as empty. THIS is what 'empty' means."""
    return ''.join(el.itertext()).strip()
# forms in these language scripts carry recordings/derived data — never 'empty',
# never strip (e.g. nml-Zxxx-x-audio):
_CLEAN_PROTECTED_CODES=tuple(c for c in (langtags.audio_code,
                        langtags.phonetic_code, langtags.tone_code,
                        langtags.machine_transcription_code) if c)
def _clean_deep_sig(el):
    """Hashable deep signature for EXACT comparison: tag, sorted attributes,
    normalized own text, and children IN ORDER. A bad-merge copy is verbatim, so
    order matters; a merely reordered near-copy is NOT called exact and falls to
    the near-duplicate report instead."""
    return (el.tag,
            tuple(sorted(el.attrib.items())),
            _clean_norm_text(el),
            tuple(_clean_deep_sig(c) for c in el))
def _clean_ident(el):
    """Short human label of an element, for the report."""
    bits=[el.tag]
    for k in ('id','guid','lang','name','type','value','href'):
        if k in el.attrib:
            bits.append(f"{k}={el.attrib[k]}")
    t=_clean_content(el)
    if t:
        bits.append(f"text={t!r}")
    return ' '.join(bits)
def _clean_near_key(el):
    """Identity key that a bad-merge near-duplicate would share (so we only
    compare like with like, and stay O(n) instead of O(n^2) over all siblings)."""
    a=el.attrib
    return a.get('guid') or a.get('id') or a.get('lang') or a.get('name') or ''
def _clean_similarity(a,b):
    """0..1 similarity of two same-tag elements: fraction of children shared (by
    deep signature) blended with own attribute/text agreement. 1.0 == exact."""
    if a.tag!=b.tag:
        return 0.0
    if _clean_deep_sig(a)==_clean_deep_sig(b):
        return 1.0
    ac=collections.Counter(_clean_deep_sig(c) for c in a)
    bc=collections.Counter(_clean_deep_sig(c) for c in b)
    inter=sum((ac & bc).values()); union=sum((ac | bc).values())
    child=inter/union if union else 1.0
    keys=set(a.attrib)|set(b.attrib)
    own_match=sum(1 for k in keys if a.attrib.get(k)==b.attrib.get(k))
    own_match+=1 if _clean_norm_text(a)==_clean_norm_text(b) else 0
    own=own_match/(len(keys)+1)
    score=(0.7*child+0.3*own) if (len(a) or len(b)) else own
    return round(score,4)
def _clean_child_diff(a,b):
    """(only_in_a, only_in_b): idents of child nodes whose deep signature is in
    one element but not the other — the concrete differences to reconcile."""
    aset={_clean_deep_sig(c) for c in a}
    bset={_clean_deep_sig(c) for c in b}
    only_a=[_clean_ident(c) for c in a if _clean_deep_sig(c) not in bset]
    only_b=[_clean_ident(c) for c in b if _clean_deep_sig(c) not in aset]
    return only_a,only_b
def _clean_is_empty_sense(sense):
    """A sense with nothing meaningful: no glossed text, no definition/field
    text, and no grammatical-info, example, illustration, or trait."""
    if any(_clean_content(g) for g in sense.findall('gloss')):
        return False
    if any(_clean_content(d) for d in sense.findall('definition')):
        return False
    if any(_clean_content(f) for f in sense.findall('field')):
        return False
    for t in ('grammatical-info','example','illustration','trait'):
        if sense.find(t) is not None:
            return False
    return True
def _clean_entry_langs(entry):
    """Langs carried by NON-empty glosses and definition forms in an entry — the
    LWC languages a lexical-unit form must not merely echo (Rule 3)."""
    langs=set()
    for g in entry.iter('gloss'):
        if g.get('lang') and _clean_content(g):
            langs.add(g.get('lang'))
    for d in entry.iter('definition'):
        for f in d.findall('form'):
            if f.get('lang') and _clean_content(f):
                langs.add(f.get('lang'))
    return langs
def _clean_removal_reason(child, parent_tag, entry_langs,
                          remove_empty, apply_rule3):
    """Why (if at all) a child should be removed, independent of duplication.
    Deliberately narrow (per field testing):
      * Rule 3: a lexical-unit <form> whose lang echoes a gloss/definition lang;
      * an EMPTY <form> (no <text> content and no annotation) — but NEVER a
        recorded/derived form (audio/tone/phonetic/machine) and NEVER a form
        inside a <field> (e.g. SILCAWL data);
      * an empty <sense> (safety net).
    Glosses are NEVER removed (they're needed), and a <definition> element is
    KEPT even when its empty <form> children are stripped by the empty-form rule.
    Returns a short reason string, or None to keep."""
    tag=child.tag
    if tag=='form':
        lang=child.get('lang') or ''
        if any(code in lang for code in _CLEAN_PROTECTED_CODES):
            return None                       # recorded/derived form: keep
        if parent_tag=='field':
            return None                       # field data (e.g. SILCAWL): keep
        if (apply_rule3 and parent_tag=='lexical-unit'
                and lang in entry_langs):
            return 'lexical-unit form duplicates a gloss/definition lang'
        if (remove_empty and not _clean_content(child)
                and child.find('annotation') is None):
            return 'empty form'
    elif remove_empty and tag=='sense' and _clean_is_empty_sense(child):
        return 'empty sense'
    return None
def clean_lift_tree(root, near_threshold=0.6, remove_exact=True,
                    remove_empty=True, apply_rule3=True):
    """In place over a parsed LIFT tree:
      * remove EXACT-duplicate sibling nodes (deep-identical), keeping the first;
      * remove empty <form>s and empty <sense>s; strip empty <form> children of
        a <definition> but KEEP the definition; NEVER remove glosses, nor
        recorded/derived forms (audio/tone/phonetic/machine), nor <field> forms
        (remove_empty);
      * remove a lexical-unit <form lang=L> when L is a gloss/definition lang in
        the same entry — the LWC-in-lexical-unit pollution (apply_rule3);
      * collect NEAR-duplicate sibling pairs (same tag + shared identity key,
        similarity in [near_threshold, 1.0)) for manual/follow-up reconciliation.
    Returns (removed, near): lists of report dicts. remove_exact=False keeps
    exact duplicates (still reported); the other rules act independently."""
    removed=[]; near=[]
    def walk(parent, where, entry_langs):
        # 1. rule-based removals: Rule 3 + empty content (predicate per node)
        if remove_empty or apply_rule3:
            for child in list(parent):
                reason=_clean_removal_reason(child, parent.tag, entry_langs,
                                             remove_empty, apply_rule3)
                if reason:
                    removed.append({'where':where,'node':_clean_ident(child),
                                    'reason':reason,'removed':True})
                    parent.remove(child)
        # 2. exact-duplicate removal + near-duplicate report, per tag group
        by_tag=collections.OrderedDict()
        for child in list(parent):
            by_tag.setdefault(child.tag,[]).append(child)
        for tag,kids in by_tag.items():
            if len(kids)<2:
                continue
            seen={}; survivors=[]
            for child in kids:
                sig=_clean_deep_sig(child)
                if sig in seen:                 # EXACT duplicate of an earlier sibling
                    removed.append({'where':where,'node':_clean_ident(child),
                                    'reason':'exact duplicate',
                                    'removed':bool(remove_exact)})
                    if remove_exact:
                        parent.remove(child)
                    continue
                seen[sig]=child; survivors.append(child)
            # NEAR duplicates: compare only survivors that share an identity key
            buckets=collections.OrderedDict()
            for s in survivors:
                buckets.setdefault(_clean_near_key(s),[]).append(s)
            for key,group in buckets.items():
                for i in range(len(group)):
                    for j in range(i+1,len(group)):
                        sc=_clean_similarity(group[i],group[j])
                        if near_threshold<=sc<1.0:
                            only_a,only_b=_clean_child_diff(group[i],group[j])
                            near.append({'where':where,'tag':tag,'score':sc,
                                        'a':_clean_ident(group[i]),
                                        'b':_clean_ident(group[j]),
                                        'only_in_a':only_a,'only_in_b':only_b})
        # 3. recurse into survivors, carrying the enclosing entry's gloss/def langs
        for child in list(parent):
            child_langs=(_clean_entry_langs(child) if child.tag=='entry'
                         else entry_langs)
            label=child.tag
            ident=child.get('guid') or child.get('id')
            if ident:
                label+=f"[{ident}]"
            walk(child, (where+'/'+label) if where else label, child_langs)
    walk(root,'',set())
    return removed,near
def clean_lift_file(inpath, outpath=None, near_threshold=0.6,
                    remove_exact=True, remove_empty=True, apply_rule3=True,
                    report=True):
    """Parse a LIFT file, apply the cleanup rules, report near-duplicates, and
    (only if outpath is given) write the cleaned tree — so leaving outpath off is
    a safe report-only dry run. Returns (removed, near)."""
    tree=et.parse(inpath)
    removed,near=clean_lift_tree(tree.getroot(), near_threshold,
                                 remove_exact, remove_empty, apply_rule3)
    if report:
        applied=sum(1 for r in removed if r.get('removed'))
        print(f"# clean_lift: {inpath}")
        print(f"# nodes removed: {applied} (of {len(removed)} flagged)")
        for r in removed:
            kept='' if r.get('removed') else '  [kept: remove_exact=False]'
            print(f"  [{r.get('reason','dup')}]  {r['where']}  ::  {r['node']}{kept}")
        print(f"# near-duplicates to review (>= {near_threshold}): {len(near)}")
        for n in sorted(near,key=lambda x:-x['score']):
            print(f"  NEAR {n['score']}  {n['where']}  ({n['tag']})")
            print(f"        a: {n['a']}")
            print(f"        b: {n['b']}")
            if n['only_in_a']:
                print(f"        only in a: {n['only_in_a']}")
            if n['only_in_b']:
                print(f"        only in b: {n['only_in_b']}")
    if outpath:
        tree.write(outpath, encoding='UTF-8', xml_declaration=True)
        if report:
            print(f"# wrote cleaned tree to {outpath}")
    return removed,near
def textornone(x):
    try:
        return x.text
    except AttributeError:
        return x
MEDIA_FRAGMENT=re.compile(r'#t=([0-9.]*),([0-9.]*)$')
def split_media_fragment(value):
    """'story.ogg#t=12.340,12.810' -> ('story.ogg', (12.34, 12.81));
    'word.wav' -> ('word.wav', None). Either time may be empty (from the
    start / to the end), as in W3C media fragments."""
    m=MEDIA_FRAGMENT.search(value)
    if not m:
        return value,None
    start,end=(float(x) if x else None for x in m.groups())
    return value[:m.start()],(start,end)
def media_fragment(filename,start,end):
    """The inverse of split_media_fragment, in milliseconds' precision (as the
    texts file stores times)."""
    return f"{filename}#t={start:.3f},{end:.3f}"
def setlistsofanykey(dict):
    #This reduces a dictionary with lists as values to one list, without dups
    return set([i for l in dict for i in dict[l]])
def nodehasform(node):
    for child in node:
        if child.tag == 'form':
            return True
def atleastoneexamplehaslangformmissing(examples,lang):
    for example in examples:
        if examplehaslangform(example,lang) == False:
            return True
    return False
def examplehaslangform(example,lang):
    if example.find("form[@lang='{}']".format(lang)):
        log.debug(_("langform found!"))
        return True
    log.debug(_("No langform found!"))
    return False
def buildurl(url):
    val_u0 = url[0]
    log.log(2,_('BaseURL: {url}').format(url=val_u0))
    val_u1 = url[1]
    log.log(2,_('Arguments: {args}').format(args=val_u1))
    return url[0].format(**url[1]) #unpack the dictionary
def removenone(url):
    """Remove any attribute reference whose value is 'None'. I only use
    '@name="location"' when using @value, so also remove it if @value=None."""
    """Confirm that r is correct here"""
    nonattr=re.compile(r'(\[@name=\'location\'\])*\[[^\[]+None[^\[]+\]')
    newurl=nonattr.sub('',url)
    return newurl
def getnow():
    return datetime.datetime.now(datetime.UTC).isoformat()[:-7]+'Z'
    # return datetime.datetime.utcnow().isoformat()[:-7]+'Z'
def another():
    #This should be a class, constructed...
    a=attribdict={}
    a['template']={
        'cm': "Give a prose description here",
        'url': (("url in the XML file, variables OK"
        ),['guid','senseid','ps']),
        'attr': 'script'}
    a['entry']= {
        'cm': 'use to get entries with a given guid or senseid',
        'url':(("entry[@guid='{guid}']/sense[@id='{senseid}']/.."
                ),['guid','senseid']),
        'attr':'node'}
    a['example']={
        'cm': 'use to get examples with a given guid or senseid',
        'url':(("entry[@guid='{guid}']/sense[@id='{senseid}']/example"
                ),['guid','senseid']),
        'attr':'node'}
    a['examplebylocation']={
        'cm': 'use to get examples with a given guid or senseid',
        'url':(("entry[@guid='{guid}']/sense[@id='{senseid}']/example"
                "/field[@type='location']/form[text='{location}']/../.."
                ),['guid','senseid','location']),
        'attr':'node'}
    a['guidbyps']={
        'cm': 'use to get guids of entries with a given ps',
        'url':(("entry[@guid='{guid}']/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                ),['guid','senseid','ps']),
        'attr':'guid'}
    a['senseidbyps']={
        'cm': 'use to get ids of senses with a given ps',
        'url':(("entry/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                ),['senseid','ps']),
        'attr':'id'}
    a['guidwanyps']={
        'cm': 'use to get guids of entries with any ps',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense[@id='{senseid}']/grammatical-info[@value]/../.."
                ),['guid','analang','senseid']),
        'attr':'guid'}
    a['senseidwanyps']={
        'cm': 'use to get ids of senses with any ps',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense[@id='{senseid}']/grammatical-info[@value]/.."
                ),['guid','analang','senseid']),
        'attr':'id'}
    a['guidbypronfield']={
        'cm': 'use to get guids of entries with fields at the '
            'pronunciation level',
        'url':(("entry[@guid='{guid}']"
            "/lexical-unit/form[@lang='{analang}']/../.."
            "/sense[@id='{senseid}']/grammatical-info[@value='{ps}']/../.."
            "/pronunciation"
            "/trait[@name='location'][@value='{location}']/.."
            "/form[@lang='{analang}']/.."
            #lang could be any:
            "/field[@type='{fieldtype}']/form[@lang='{lang}']/../../.."
            ),['guid','analang','senseid','ps','location',
                                        'fieldtype','lang']),
        'attr':'guid'}
    a['guidbypronfieldvalue']={
        'cm': 'use to get guids of entries with fields at the '
                'pronunciation level',
        'url':(("entry[@guid='{guid}']"
            "/lexical-unit/form[@lang='{analang}']/../.."
            "/sense[@id='{senseid}']/grammatical-info[@value='{ps}']/../.."
                "/pronunciation"
                "/trait[@name='location'][@value='{location}']/.."
                "/form[@lang='{analang}']/.."
                "/field[@type='{fieldtype}']"
                "/form[@lang='{lang}'][text='{fieldvalue}']"
                "/../../.." # ^ lang could be any
                ),['guid','analang','senseid','ps','location',
                                'fieldtype','lang','fieldvalue']),
        'attr':'guid'}
    a['senseidbyexfieldvalue']={
        'cm': 'use to get guids of entries with fields at the '
                'example level',
        'url':(("entry[@guid='{guid}']"
                # "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense[@id='{senseid}']"
                    "/grammatical-info[@value='{ps}']/.."
                    "/example"
                    "/field[@type='location']"
                    "/form[@lang='{glosslang}'][text='{location}']"
                    "/../.."
                    "/field[@type='{fieldtype}']"
                    "/form[@lang='{glosslang}']"
                    "[text='{fieldvalue}']/../../.."
                ),['guid','analang','senseid','ps','glosslang',
                            'location','fieldtype','fieldvalue']),
        'attr':'id'}
    a['guidbyexfieldvalue']={
        'cm': 'use to get guids of entries with fields at the '
                'example level',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense"
                    "/grammatical-info[@value='{ps}']/.."
                    "/example"
                    "/field[@type='location']"
                    "/form[@lang='{glosslang}'][text='{location}']"
                    "/../.."
                    "/field[@type='{fieldtype}']"
                    "/form[@lang='{glosslang}']"
                    "[text='{fieldvalue}']/../../../.."
                ),['guid','analang','ps','location','glosslang',
                                        'fieldtype','fieldvalue']),
        'attr':'guid'}
    a['guidbysensefield']={
        'cm': 'use to get guids of entries with fields at the '
                'sense level',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense"
                "/grammatical-info[@value='{ps}']/.."
                "/field[@type='{fieldtype}']/../.."
                ),['guid','analang','ps','fieldtype']),
        'attr':'guid'}
    a['guidbyentryfield']={
        'cm': 'use to get guids of entries with fields at the '
                                                    'entry level',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/field[@type='{fieldtype}']/.."
                ),['guid','analang','senseid','ps','fieldtype']),
        'attr':'guid'}
    a['guidbylang']={
        'cm': 'use to get guids of all entries with lexeme of a '
                        'given lang (or not)',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit/form[@lang='{analang}']/../.."
                ),['guid','analang']),
        'attr':'guid'}
    a['guidbysenseid']={
        'cm': 'use to get guids of sense with particular id',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']/.."
                ),['guid','senseid']),
        'attr':'guid'}
    a['guid']={
        'cm': 'use to get guids of all entries (no qualifications)',
        'url':(("entry[@guid='{guid}']"
                ),['guid']),
        'attr':'guid'}
    a['senseid']={
        'cm': 'use to get ids of all senses (no qualifications)',
        'url':(("entry"
                "/sense[@id='{senseid}']"
                ),['senseid']),
        'attr':'id'}
    a['senseidbytoneUFgroup']={
        'cm': 'use to get ids of all senses by tone group',
        'url':(("entry"
                "/sense[@id='{senseid}']"
                "/field[@type='{fieldtype}']"
                "/form[@lang='{lang}'][text='{form}']/../.."
                ),['senseid','fieldtype','lang','form']),
        'attr':'id'}
    a['guidbylexeme']={
        'cm': 'use to get guid by ps and lexeme in the specified '
                            'language (no reference to fields)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/lexical-unit"
                "/form[@lang='{analang}'][text='{form}']"
                "/../.." # ^ [.='text'] not until python 3.7
                ),['guid','senseid','ps','analang','form']),
        'attr':'guid'}
    a['guidbysense']={
        'cm': 'use to get guid by ps and citation form in the '
                    'specified language (no reference to fields)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']/.."
                ),['guid','senseid']),
        'attr':'guid'}
    a['senseidbylexeme']={
        'cm': 'use to get senseid by ps and lexeme in the '
                    'specified language (no reference to fields)',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit"
                "/form[@lang='{analang}'][text='{form}']/../.."
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                ),['guid','analang','form','senseid','ps']),
        'attr':'id'}
    a['guidbycitation']={
        'cm': 'use to get guid by ps and citation form in the '
                    'specified language (no reference to fields)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/citation"
                "/form[@lang=guid'{analang}'][text='{form}']"
                "/../.." # ^ [].='text'] not until python 3.7
                ),['guid','senseid','ps','analang','form']),
        'attr':'guid'}
    a['toneUFfieldvalue']={
        'cm': 'use to get tone UF values of all senses within the '
                'constraints specified.',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/field[@type='{fieldtype}']"
                "/form[@lang='{lang}']/text"
                ),['guid','senseid','ps','fieldtype','lang']),
        'attr':'nodetext'}
    a['lexemenode']={
        'cm': 'use to get lexemes of all entries with a form '
                'in the specified language (no reference to fields)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/lexical-unit/form[@lang='{analang}']"
                ),['guid','senseid','ps','analang']),
        'attr':'node'}
    a['lexeme']={
        'cm': 'use to get lexemes of all entries with a form in '
                'the specified language (no reference to fields)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/lexical-unit/form[@lang='{analang}']/text"
                ),['guid','senseid','ps','analang']),
        'attr':'nodetext'}
    a['citationnode']={
        'cm': 'use to get citation forms of one or all entries '
                'with a form in the specified language (no '
                'reference to fields)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/citation/form[@lang='{analang}']"
                ),['guid','senseid','ps','analang']),
        'attr':'node'}
    a['citation']={
        'cm': 'use to get citation forms of one or all entries '
        'with a form in the specified language (no reference '
        'to fields)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/citation/form[@lang='{analang}']/text"
                ),['guid','senseid','ps','analang']),
        'attr':'nodetext'}
    a['definitionnode']={
        'cm': 'use to get definition nodes of entries',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/definition"
                "/form[@lang='{glosslang}']"
                ),['guid','senseid','ps','glosslang']),
        'attr':'node'}
    a['definition']={
        'cm': 'use to get definitions of entries',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/definition"
                "/form[@lang='{glosslang}']/text"
                ),['guid','senseid','ps','glosslang']),
        'attr':'nodetext'}
    a['glossnode']={
        'cm': 'use to get gloss nodes',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/gloss[@lang='{glosslang}']"
                ),['guid','senseid','ps','glosslang']),
        'attr':'node'}
    a['gloss']={
        'cm': 'use to get glosses of entries',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/gloss[@lang='{glosslang}']/text"
                ),['guid','senseid','ps','glosslang']),
        'attr':'nodetext'}
    a['fieldnode']={
        'cm': 'use to get whole field nodes (to modify)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/field[@type='{fieldtype}']/form[@lang='{lang}']"
                "/.."
                ),['guid','senseid','ps','fieldtype','lang']),
        'attr':'node'}
    a['fieldname']={
        'cm': 'use to get value(s) for type of field in sense',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/field"
                ),['guid','senseid','ps']),
        'attr':'type'}
    a['fieldvalue']={
        'cm': 'use to get value(s) for field(s) of a specified '
                '(or all) type(s) with a form in the specified (or '
                'any) language for one or all entries (no '
                'reference to fields, nor to lexeme form language)',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/field[@type='{fieldtype}']"
                "/form[@lang='{lang}']/text" #This can be ANY lang.
                ),['guid','senseid','ps','fieldtype','lang']),
        'attr':'nodetext'}
    a['pronunciationbylocation']={
        'cm': 'use to get value(s) for pronunciation information '
                                        'for a given location',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/pronunciation"
                "/trait[@name='location'][@value='{location}']"
                "/../form[@lang='{analang}']/text"
                ),['guid','senseid','ps','location','analang']),
        'attr':'nodetext'}
    a['pronunciationfieldname']={
        'cm': 'use to get value(s) for a field type of a specified '
        '(or not) location',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/pronunciation"
                "/trait[@name='location'][@value='{location}']"
                "/../field"),['guid','senseid','ps','location']),
        'attr':'type'}
    a['pronunciationfieldvalue']={
        'cm': 'use to get value(s) for <<document later>>',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/pronunciation"
                "/trait[@name='location'][@value='{location}']/.."
                "/field[@type='{fieldtype}']"
                "/form[@lang='{lang}']/text"
                ),['guid','senseid','ps','location','fieldtype',
                'lang']), #not necessarily glosslang or analang...
        'attr':'nodetext'}
    a['exfieldvaluenode']={
        'cm': 'use to get values of fields at the example level',
        'url':(("entry[@guid='{guid}']"
                # "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense[@id='{senseid}']"
                    "/grammatical-info[@value='{ps}']/.."
                    "/example"
                    "/field[@type='location']"
                    "/form[@lang='{glosslang}']"
                        "[text='{location}']/../.."
                    "/field[@type='{fieldtype}']"
                    "/form[@lang='{glosslang}']/text"
                ),['guid','analang','senseid','ps','glosslang',
                                        'location','fieldtype']),
        'attr':'node'}
    a['exfieldlocation']={
        'cm': 'use to get location of fields at the example level',
        'url':(("entry[@guid='{guid}']"
                "/lexical-unit/form[@lang='{analang}']/../.."
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/example"
                "/field[@type='location']"
                "/form[@lang='{glosslang}']/text"
                ),['guid','analang','senseid','ps','glosslang']),
        'attr':'nodetext'}
    a['pronunciationfieldlocation']={
        'cm': 'use to get value(s) for pronunciation location'
                                                    '/context',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/pronunciation"
                "/field[@type='{fieldtype}']/.."
                "/trait[@name='location']"
                ),['guid','senseid','ps','fieldtype']),
        'attr':'value'}
    a['pronunciation']={
        'cm': 'use to get value(s) for pronunciation in fields '
                                        'with location specified',
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/pronunciation"
                "/trait[@name='location'][@value='{location}']/.."
                "/form[@lang='{glosslang}']/text"
                ),['guid','senseid','ps','location','glosslang']),
        'attr':'nodetext'}
    a['lexemelang']={
        'cm': "analysis languages used in lexemes",
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/lexical-unit/form"
                ),['guid','senseid','ps']),
        'attr': 'lang'}
    a['citationlang']={
        'cm': "analysis languages used in citation forms",
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/citation/form"
                ),['guid','senseid','ps']),
        'attr': 'lang'}
    a['pronunciationlang']={
        'cm': "analysis languages used in citation forms",
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/../.."
                "/pronunciation/form"
                ),['guid','senseid','ps']),
        'attr': 'lang'}
    a['glosslang']={
        'cm': "gloss languages used in glosses",
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/gloss"
                ),['guid','senseid','ps']),
        'attr': 'lang'}
    a['defnlang']={
        'cm': "gloss languages used in definitions",
        'url':(("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info[@value='{ps}']/.."
                "/definition"
                "/form"),['guid','senseid','ps']),
        'attr': 'lang'}
    a['illustration']={
        'cm': "Illustration by entry",
        'url': (("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']/illustration"
                ),['guid','senseid','ps']),
        'attr': 'href'}
    a['ps']={
        'cm': "Part of speech, or grammatical category",
        'url': (("entry[@guid='{guid}']"
                "/sense[@id='{senseid}']"
                "/grammatical-info"
                ),['guid','senseid']),
        'attr': 'value'}
    #URLs for sense nodes:
    a['senselocations']={
        'cm': 'use to get location of fields at the example level, for a '
                'given sense',
        'url':(("example"
                "/field[@type='location']"
                "/form[@lang='{glosslang}']/text"
                ),['glosslang']),
        'attr':'text'}
    a['examplewfieldlocvaluefromsense']={
        'cm': 'use to get an example with a given tone/exfield '
                            'when you have the sense node.',
        'url':(("example/field[@type='location']"
                    "/form[text='{location}']/../.."
                    "/field[@type='{fieldtype}']"
                    "/form[text='{fieldvalue}']/../.."
                    ),['location','fieldtype','fieldvalue']),
            'attr':'nodetext'}
    #URLs for example nodes:
    a['exampletest']={
        'cm': 'use to get an example with a given tone/exfield '
                            'when you have the sense node.',
        'url':(("field[@type='location']"
                    "/form[text='{location}']/../.."
                    "/field[@type='{fieldtype}']"
                    "/form[text='{fieldvalue}']/../.."
                    ),['location','fieldtype','fieldvalue']),
            'attr':'nodetext'}
    a['glossofexample']={
        'cm': 'use to get glosses/translations of examples',
        'url':(("translation[@type='Frame translation']"
                    "/form[@lang='{glosslang}']/text"
                ),['glosslang']),
        'attr':'nodetext'}
    a['formofexample']={
        'cm': 'use to get analang forms of examples',
        'url':(("form[@lang='{lang}']/text"
                ),['lang']),
        'attr':'nodetext'}
def printurllog(lift):
    log.info('\n'+'\n'.join([str(x)+'\n  '+str(y.url) for x,y in lift.urls.items()]))
def form_similarity(x,y):
    # log.info(f'similarity between {x} and {y} is {str(len(set(x)&set(y))/(len(x)+len(y)/2))}')
    if x and y:
        return len(set(x)&set(y))/(len(x)+len(y)/2)
def analyze_relationships(filenames,list_all=False,do_pairs=False):
    # codes=[pathlib.Path(filename).stem for filename in filenames]
    lifts={pathlib.Path(filename).stem:LiftXML(filename) for filename in filenames}
    lifts_ordered=sorted(lifts)
    lifts_reversed=lifts_ordered[-1:-len(lifts_ordered)-1:-1]
    print(lifts_ordered)
    import itertools
    language_pairs=[i for i in itertools.combinations(lifts_ordered, 2)]
    print(language_pairs)
    for i in language_pairs: #for x,y doesn't work here, despite this producing tuples
        print('i:',i, type(i))
    stats_by_language_pair={i:[] for i in language_pairs}
    if list_all:
        log.info('\t'.join(['code:']+lifts_ordered))
    for i in range(1,1701):
        i='0'*(4-len(str(i)))+str(i)
        #just pull these once each:
        forms={f:lifts[f].sensesbyword_list_n[i].ftypes['lc'].textvaluebylang() 
                for f in lifts_ordered}
        # log.info(f"Found {len(forms)} form keys")
        # log.info(f"Found {len([v for k,v in forms.items() if v])} form values: \n"
        #         f"{[v for k,v in forms.items() if v]}")
        if list_all:
            text_bits=[i]+[forms[f] for f in lifts_ordered]
            log.info('\t'.join([i if i else '' for i in text_bits]))
        if do_pairs:
            for x,y in language_pairs:
                stats_by_language_pair[(x,y)].append(form_similarity(forms[x],forms[y]))
        # for l in language_pairs:
        #     log.info(f"{l}\t{stats_by_language_pair[l]}")
        # if int(i)>2:
        #     break
    if do_pairs:
        stats_by_language_pair={k:[i for i in v if i] 
                                for k,v in stats_by_language_pair.items()}
        import numpy as np
        #just list, probably not needed:
        # for i in language_pairs:
        #     log.info(f"{i}\t{np.mean(stats_by_language_pair[i]):.2f}"
        #             f"±{np.std(stats_by_language_pair[i]):.2f}")

        # make a table with mean and stdev:
        log.info('\t'.join(['']+lifts_reversed)) #column headers
        for r in lifts_ordered:
            text=[r]+[f"{np.mean(stats_by_language_pair[(r,y)]):.2f}"
                    f"±{np.std(stats_by_language_pair[(r,y)]):.2f}" 
                    for y in lifts_reversed
                    if (r,y) in stats_by_language_pair]
            log.info('\t'.join(text))
def revert_stuff(**kwargs):
    for sense in lift.senses:
        for ftype in sense.ftypes:
            for lang in sense.ftypes[ftype].forms:
                sense.ftypes[ftype].forms[lang].revertif(**kwargs)
def update_langtags(codes_to_change):
    def make_filename():
        if 'folder' in lang:
            return home+lang['folder']+'/'+away
        else:
            return home+away
    for lang in codes_to_change:
        print("Not doing anything yet!")    
        home="/home/kentr/Assignment/Tools/WeSay/"
        away=lang['fromcode']+'/'+lang['fromcode']+'.lift'
        lift=LiftXML(make_filename())
        lift.convert_langtag(lang['fromcode'],lang['tocode'])
        away=lang['fromcode']+'/'+lang['tocode']+'.lift' #leave dir alone
        lift.write(filename=make_filename())
if __name__ == '__main__':
    try: #Allow this module to be used without translation
        _
    except NameError:
        def _(x):
            return x
    import time #for testing; remove in production
    logsetup.setlevel('INFO',log) #for this file
    # def _(x):
    #     return str(x)
    """To Test:"""
    # loglevel='Debug'
    # filename="/home/kentr/Assignment/Tools/WeSay/wmg/wmg.lift"
    # filename="/home/kentr/Assignment/Tools/WeSay/Demo_en/Demo_en.lift"
    codes_to_change=[
                    {'folder':'LALIA','fromcode':'lal', 'tocode':'lal-x-3886'},
                    {'folder':'LOKUTSHU','fromcode':'ksv', 'tocode':'ksv-x-1564'},
                    #This was done in error, not just updating to fuller codes:
                    {'folder':'LOMBOLE','fromcode':'lol', 'tocode':'mdq-x-1592'},
                    {'folder':'LOMOMA','fromcode':'lol', 'tocode':'lol-x-HIS30149'},
                    {'folder':'LONGALE','fromcode':'lol', 'tocode':'lol-x-HIS30148'},
                    {'folder':'LOTSWA NORTH','fromcode':'lol', 'tocode':'lol-x-HIS30147'},
                    {'folder':'LOEKI','fromcode':'lol', 'tocode':'lol-x-HIS30146'},
                    #also an error (mine):
                    {'fromcode':'lol-x-his30249', 'tocode':'lse-x-his30249'},
                    ]
    """LALIA   lal-x-3886
    LOEKI   lol-x-HIS30146
    LOKUTSHU   ksv-x-1564
    LOMBOLE   mdq-x-1592
    LOMOMA   lol-x-HIS30149
    LONGALE  lol-x-HIS30148
    'LOTSWA NORTH' lol-x-HIS30147
    """
    # update_langtags(codes_to_change)
    import glob 
    filenames=[i for d in ['lol','lse','lal','ksv','mdq']    # if '101' not in i and '242' not in i
            for i in glob.glob(f"/home/kentr/Assignment/Tools/WeSay/{d}-x-*/{d}*.lift")
                ]
    codes=[
        # 'ksv-x-1564',
        # 'mdq-x-1592',
        'lol-x-his30101',
        'lol-x-his30102',
        'lol-x-his30146',
        'lol-x-his30103',
        'lol-x-his30100',
        'lol-x-his30255',
        'lse-x-his30249',
        'lal-x-3886',
        'lol-x-his30147',
        'lol-x-his30148',
        'lol-x-his30231',
        'lol-x-his30240',
        'lol-x-his30242',
        'lol-x-his30243',
        'lol-x-his30253',
    ]
    filenames=[f"/home/kentr/Assignment/Tools/WeSay/{d}/{d}.lift" for d in codes]

    # analyze_relationships(filenames,list_all=False,do_pairs=True)
    lifts={}
    for filename in filenames:
        lifts[filename]=LiftXML(filename)
    def report():
        for filename in filenames:
            log.info(filename)
            lifts[filename].report_counts()
    report()
    exit()
    # lc_source='/home/kentr/Assignment/Tools/WeSay/ln-CD/ln-CD.lift'
    # # code= #103 #240 #255 lingala
    # lift=LiftXML(lc_source)
    # gloss_target='/home/kentr/bin/raspy/azt/lift_templates/SILCAWL/SILCAWL.lift'
    # copy_lc_to_new_lift_gloss(lift_w_lc=lift,
    #                             lift_target=gloss_target,
    #                             analang='ln-CD')
    code_number=100 #lol-x-HIS30148
    code=code1=f"lol-x-his30{str(code_number)}"
    # code="lol-x-his30147"
    code="lol-x-test"
    filename=f"/home/kentr/Assignment/Tools/WeSay/{code}/{code1}.lift"
    lift=LiftXML(filename)
    # sids=['eye_5e67f88d-f0f0-42d1-a10e-6a7abaac05a4', 'cheek_3fb09846-1194-42a5-ac75-a48eeb9541f9', 'deaf (mute) person_16a6f5e4-9597-4a3b-9331-fb7af5760aae', 'body_791094f2-a82b-4650-81d8-c3b6145d2be4', 'market (n)_a2e9cd5b-fdc4-4646-9c65-beec5380703f', 'anvil_90ce0211-ae56-48d9-8331-722bdd9a15f5', 'fist_0e0fc867-e56a-4df5-861a-1cb24d861037', 'snore_85715999-b0c2-435e-9b76-faa0ac8cb8ef', 'stupid person_603cf053-b6ea-4330-b241-a3c67fa02910', 'molar tooth_3358ff15-0d02-4667-aa39-8cc1dd46c496', 'beard_4ad57748-4eab-49bd-ad58-72cf41e653bd', 'death_4aa78a64-4e70-48b2-99be-e75783c1ae64', 'namesake_fdf18d0d-05ae-407b-b435-a6f740f4b5e6', 'labret, lip plug, lip disk_6fba2be0-1651-43ee-a425-1af030ea7cef', 'news_1754ff73-86be-4029-a1bf-00626b0bd5b0', 'nose_c6327beb-5bb7-4ce5-9def-078dedbb79da', 'shoulder_84c5c175-f73b-4c0f-acdd-78cde3a43d31', 'ring (finger)_2e427051-a799-40d2-b726-4c098d74b3e9', 'startle, surprise_4368e622-37cd-4e77-a45b-052c3ab3e5e5', 'cheek_3fb09846-1194-42a5-ac75-a48eeb9541f9', 'breastbone_6198bc00-ea9a-42ee-9dda-dbb6509fe66b', 'thigh_20efd25d-d864-465a-bb96-1dd47ffcef76', 'bone_0380a162-8a06-432d-822a-e4d157ec427d', 'ear_eb5309e8-d195-49d7-98f8-dda716e2e0ac', 'vagina_204835a3-9283-4857-b4df-cd3a1bb78bd6', 'hammer_75ba703b-ebe7-488e-b85d-707d0c1cc6bb', 'breast_0d1c046d-e7d0-48e6-b34f-0461b8590f92', 'eyelid_19d4a1a6-a714-42f3-964b-2e35e972b636', 'camp, encampment_97f9b465-e0c4-4579-8232-5661637a5182', 'tendon_dda99e32-47f6-424e-99ed-3a11fdf95c37', 'eyebrow_0dcd17d1-880f-4749-9454-97377ef6e551', 'cheek_3fb09846-1194-42a5-ac75-a48eeb9541f9', 'lime, whitewash_ab2486d1-b568-43c5-a1f7-7d2f66c87b39', 'vagina_204835a3-9283-4857-b4df-cd3a1bb78bd6', 'calabash_9a45649f-6bf2-46e7-b078-baee176cb40d'
    #                 ]:
    # for sid in sids
    #     print(lift.sensedict[sid].annotations_to_update())
    #     
# for code in [100,101,102,231,253,242,243]: #103#240#242#243 #100,101,102,231,253,255
    #     filename=f"/home/kentr/Assignment/Tools/WeSay/lol-x-his30{str(code)}/"
    #     filename+=f"lol-x-his30{str(code)}.lift"
    #     copy_lc_to_new_lift_gloss(lift_w_lc=lift,
    #                             lift_target=filename,
    #                             analang='ln-CD')
    kwargs={'expressions':['nttt',"yi",'ɑɑ','aa',"mwãsasi","ggg", "yyy", "eee", "iii","ɔɔɔ",'ooo','lll','aaa','sss','---','___',"555",
                            'ʔ'], #in forms
            'bad_values':["yu",'yi','aa',"ue","ie","oo","oi",'ʔ','lɔsɔpɔ'] #in annotations
            }
    # revert_stuff(**kwargs) #depends on lift (above)
    # print(lift.get_segments_annotated())
    # report()
    # ---- LIFT de-duplication cleanup (bad-merge artifacts) --------------------
    # Bad merges have left EXACT-duplicate nodes (whole entries/senses/glosses/forms
    # copied verbatim). clean_lift_tree removes ONLY deep-identical sibling nodes
    # (modulo insignificant whitespace), keeping the first, and SEPARATELY reports
    # sibling nodes that are mostly-but-not-identical, so those can be reconciled by
    # hand or a follow-up rule. Nothing is written unless an output path is given
    # (so no-outpath == a safe report-only dry run). Wire __main__ when ready, e.g.:
    #     if __name__=='__main__':
    #         import sys
    #         clean_lift_file(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else None)
    def writetofile(name):
        f = open(str(name)+'.txt', 'w', encoding='utf-8') # to append, "a"
        f.write(et.prettyprint(lift.nodes))
        f.close()
    # lift.report_counts()
    # lift.convert_langtag('lol-x-HIS30147','lol-x-his30147')
    # lift.convert_langtag('lol-x-his30101','lol-x-his30100',new_already_ok=True)
    # lift.convert_langtag('id','en-US')

    # lift.write()
    print(time.time())
    # exit()
