#!/usr/bin/env python3
## coding=UTF-8
import re
import time
from utilities import logsetup
from utilities.utilities import *
try: #translation
    _
except NameError:
    def _(x):
        return x
log=logsetup.getlog(__name__)
_POLYGRAPH_NOTICED=set() # polygraphs already noticed this run (rxdict.update)
# logsetup.setlevel('INFO',log) #for this file
logsetup.setlevel('DEBUG',log) #for this file
"""This is called from a number of places"""
framerx=re.compile('__') #replace this w/data in frames.
def slashdash(x):
    return sub(r'/',r'-',x)
def urlok(x):
    x=str(x) # just in case we pass a path object
    #These should each be tuple of
    # 1. a simple list of characters to strip,
    # 2. replacement
    d=("̀́̂̌̄̃᷉̋̄̏̌̂᷄᷅̌᷆᷇᷉̈","")
    # * . " / \ [ ] : ; | , # illegal in MS Windows
    p=(r"][\. /?*\\:;\|,\"><'",'_')
    l=("əéèêɛ",'e')
    o=("ô",'o')
    for i in [d,p,l,o]:
        x=re.sub('['+i[0]+']',i[1],x)
    return x
def splitxpath(x):
    """Confirm that r is correct here"""
    tag,*features=split(r'[\]\[]',x)
    attrib={}
    for f in [i for i in features if i]:
        # print('-'+f)
        key,val=split('=',f)
        key=split('^@',key)
        val=val.strip('"\'')
        # print(key,val)
        attrib[key[1]]=val
    return tag,attrib
def escapeattr(x):
    x=str(x)
    if "'" in x:
        return '\"'+x+'\"'
    else:
        return "'"+x+"'"    #b+="[@{}=\"{}\"]".format(attr,self.kwargs[attrs[attr]])
# This doesn't seem to be able to work:
# def removepicreldir(x):
#     dirs=[
#             r'pictures/',
#             r'pictures\\'
#             ]
#     for d in dirs:
#         if x.startswith(d):
#             x=x.split(d)[-1]
#     return x
def split(delre,str):
    return re.split(delre,str)
def countxiny(x,y):
    return re.subn(x, x, y)[1]
def linebreakwords(x):
    return re.sub(' ','\n',x)
def pymoduleable(x):
    """Confirm that r is correct here"""
    return re.sub(r'\.','_', str(x))
def delinebreak(x):
    return re.sub('\n','',x)
def stripquotes(x):
    try:
        return x.strip('‘’')
    except AttributeError:
        return x
"""passthrough fns"""
IGNORECASE=re.IGNORECASE
def sub(*args,**kwargs):
    # pattern, repl, string, count=0, flags=0
    # log.info("Running re.sub with args: {} and kwargs: {}".format(args,kwargs))
    return re.sub(*args,**kwargs)
def search(*args,**kwargs):
    return re.search(*args,**kwargs)
def compile(x):
    return re.compile(x, re.UNICODE)
def id(x):
    translations=[('˥˦˧˨˩', '43210'),
    (r'][  .!=(),\'/?:;+*'+'\n','_'),
    (r"][. /?*\:;|,\"><'‘’",'_'),
    ("éèê",'e'),#ɛə
    ("ô",'o')
    ]
    for t in translations:
        if len(t[0]) == len(t[1]):
            t={t[0][i]:t[1][i] for i in range(len(t[0]))}
        else:
            # for i in t[0]:
            #     print(i)
            t={i:t[1] for i in t[0]}
        x=x.translate(str.maketrans(t))
    """Confirm that r is correct here"""
    return x
def tonerxs():
    return (re.compile('[˥˦˧˨˩]+', re.UNICODE),
            re.compile(' ', re.UNICODE),
            re.compile(' ', re.UNICODE))
def texmllike(x):
    """This attempts to implement TeXMLLikeCharacterConversion.java from
    XLingPaper"""
    repls={
        '\\': "\\textbackslash{}",
        '{': "\\{",
        '}': "\\}",
        '$': "\\textdollar{}",
        '[': "{[}", #"\\textsquarebracketleft{}",
        ']': "{]}", #"\\textsquarebracketright{}",
        '&lt;': "\\textless{}",
        '&le;': "\\textless{}=",
        '&gt;': "\\textgreater{}",
        '&ge;': "\\textgreater{}=",
        '&amp;': "\\&amp;",
        '#': "\\#",
        '^': "\\^{}",
        '_': "\\_",
        '~': "\\textasciitilde{}",
        '%': "\\%",
        '|': "\\textbar{}",
        '<': "\\textless{}",
        '>': "\\textgreater{}",
        '.\u200b ': ".\\  ",
        '\u200c ': ".\\ \\ ",
        '\u200d ': ".~"
    }
    for y in repls:
        # print("Replacing",y,"with",repls[y])
        x=x.replace(y,repls[y])
    """Confirm that r is correct here"""
    x=re.sub(r'\\\\textless{}(([\?!/]|tex:)[^\\\\]*)\\\\textgreater{}',"<\\1>",x)
    return x
_TEXMLLIKE_CHARS=str.maketrans({
    '\\': "\\textbackslash{}",
    '{': "\\{",
    '}': "\\}",
    '$': "\\textdollar{}",
    '[': "{[}",
    ']': "{]}",
    '&': "\\&",
    '#': "\\#",
    '^': "\\^{}",
    '_': "\\_",
    '~': "\\textasciitilde{}",
    '%': "\\%",
    '|': "\\textbar{}",
    '<': "\\textless{}",
    '>': "\\textgreater{}",
    })
def texmllike_text(x):
    """TeXMLLikeCharacterConversion for ONE TEXT NODE's (unescaped) text.

    texmllike() above ran over the whole serialized document, markup and
    all, then tried to put the tags back with a regex that looked for TWO
    backslashes where it had written one, so no tag came back and the next
    parse failed ("this is where this currently breaks"). It also replaced
    one character at a time, so the braces of '\\textbackslash{}' were
    themselves escaped. Here: text only, one pass (2026-10-15)."""
    if not x:
        return x
    x=x.translate(_TEXMLLIKE_CHARS)
    for y,z in (('.​ ',".\\  "),('‌ ',".\\ \\ "),('‍ ',".~")):
        x=x.replace(y,z)
    return x
def texmllike_tree(root):
    """Apply texmllike_text to every text and tail in an lxml/ET tree."""
    for el in root.iter():
        if isinstance(el.tag,str): #elements; a comment's text is not output
            el.text=texmllike_text(el.text)
        el.tail=texmllike_text(el.tail)
    return root
def noparenscontent(x): #pull all content in parentheses
    if isinstance(x,str):
        """Confirm that r is correct here"""
        return re.sub(r'\(.*\)','',x)
def noparens(x): #pull just the parens
    if isinstance(x,str):
        """Confirm that r is correct here"""
        return re.sub(r'\(|\)','',x)
def glossdeftoform(x):
    # i=x
    x=noparenscontent(x)
    if isinstance(x,str):
        # x=re.sub('\(.*\)','',x)
        x=re.sub(',.*','',x) #stop at any comma
        x=re.sub('^ *','',x) #no leading spaces
        if not re.match('[A-Z]',x): #initial capital means proper name: leave it
            x=re.sub(' .*','',x) #just use the first word
        # x=re.sub('^(([^() ]+)( [^() ]+){,2})(.*)*$','\\1',x) #up to three words, no parens
        # x=re.sub(',$','',x)
        # x=re.sub(', ',',',x)
        # x=re.sub(' ','.',x)
        # log.info("glossdeftoform: {} > {}".format(i,x))
        return x
def glossifydefn(x):
    if isinstance(x,str):
        x=re.sub('^(([^() ]+)( [^() ]+){,2})(.*)*$','\\1',x) #up to three words, no parens
        x=re.sub(',$','',x)
        x=re.sub(', ',',',x)
        x=re.sub(' ','.',x)
        return x
def makeprecomposed(x):
    if x is None:
        return
    subs={'á':'á',
    'à':'à',
    'é':'é',
    'è':'è',
    'ê':'ê',
    'í':'í',
    'ì':'ì',
    'ó':'ó',
    'ò':'ò',
    'ú':'ú',
    'ù':'ù',
    }
    for s in subs:
        x=re.sub(s,subs[s],x)
    return x
def fixunicodeerrorsWindows(x):
    errordict={
                'É"': 'ɔ',
                'É›': 'ɛ',
                'É²': 'ɲ',
                'Å‹': 'ŋ',
                'Ã®': 'î',
                'Ã´': 'ô',
                'Ã¯': 'ï',
                'Ã»': 'û',
                'Ã ': 'à',
                'â€˜': '',
                'â€™': '',
                'Å"': 'œ',
                'Ã¢': 'â'
                }
    for e in errordict:
        if e in x:
            x=re.sub(e,errordict[e],x)
    return x
    # ls |grep 'É"\|É›\|É²\|Å‹\|Ã®\|Ã´\|Ã¯\|Ã»\|Ã \|â€˜\|â€™\|Å"\|Ã¢'
    # mv `ls |grep 'É"\|É›\|É²\|Å‹\|Ã®\|Ã´\|Ã¯\|Ã»\|Ã \|â€˜\|â€™\|Å"\|Ã¢'` messedup/
    # rename -n 's/É"/ɔ/g;s/É›/ɛ/g;s/É²/ɲ/g;s/Å‹/ŋ/g;s/Ã®/î/g;s/Ã´/ô/g;s/Ã¯/ï/g;s/Ã»/û/g;s/Ã /à/g;s/â€˜//g;s/â€™//g;s/Å"/œ/g;s/Ã¢/â/g' *
def stripdiacritics(check,x):
    if 'd' in check.rx:
        return check.rx['d'].sub('',x)
    return x
def segmentin(forms, glyph):
    # """This actually allows for dygraphs, etc., so I'm keeping it."""
    # for form in forms: # as: self.citationforms[lang] + self.lexemes[lang]
        if re.search(glyph,' '.join([x for x in forms if x != None])): #see if the glyph is there
            # log.info("Found glyph '{}'".format(glyph))
            return glyph #find it and stop looking, or return nothing
        # log.info("Found not glyph '{}'".format(glyph))
def inxyz(db, lang, segmentlist): #This calls the above script for each character.
    start_time=time.time() #this enables boot time evaluation
    actuals=list()
    forms=db.lcs[lang] + db.lxs[lang]
    for i in segmentlist:
        s=segmentin(forms,i)
        #log.info(s) #to see the following run per segment
        if s is not None:
            actuals.append(s)
    log.log(2,'{} {}'.format(time.time()-start_time, segmentlist)) # with this
    return list(dict.fromkeys(actuals))
def anchor(x,anchorend=False):
    if anchorend:
        x+'$'
    return '^'+x
def group(x, **kwargs):
    if kwargs.get("nocapture"):
        x='?:'+x
    return '('+x+')'
def slisttoalternations(graphemeset, **kwargs): #group=False,nocapture=False):
    """This fn takes a list (or set) of graphemes and
        orders them longest first
        separates with '|'
        (group) if kwarg['group']=True
    """
    # This '|' delimited list should never go inside of [^ ], as it will be
    # misinterpreted!!
    # This provides the form with or without one grouping
    # around the list, but with longer graphemes first (trigraphs, then
    # digraphs and decomposed characters)
    output='|'.join(sorted(graphemeset,key=len,reverse=True))
    if kwargs.get("group"):
        output=group(output, **kwargs)
    return output
def s(graphemeset, **kwargs):
    """join a list into regex format, sort for longer first, to capture
    the largest units possible."""
    polyn=kwargs.get('polyn')
    if polyn: #use all if 0
        #make the above limited by len here
        graphemeset=[i for i in graphemeset if len(i) == polyn]
    output=slisttoalternations(graphemeset, **{**kwargs, 'group': True})
    if kwargs.get('compile'):
        # log.info("Compiling {}[{}] regex {} (word={})"
        #         "".format(stype,polyn,output,word))
        return make(output, **kwargs)
    else:
        return output
def make(regex, **kwargs):
    # log.info("making regex {} with kwargs:{}".format(regex,kwargs))
    caseinsensitive=kwargs.get('caseinsensitive')
    if kwargs.get('word'):
        """To make alternations and references work correctly, this should
        already have parentheses () around each S."""
        regex='^'+regex+'$'
    if kwargs.get('caseinsensitive'):
        flags=re.UNICODE|re.IGNORECASE
    else:
        flags=re.UNICODE
    if kwargs.get('compile'):
        # DIAG (the presort regex-compile hang item): the UI froze inside re.compile here —
        # COMPILATION, not matching, so it is pattern size/shape. Say how big and
        # how long, so the next occurrence names the profile instead of leaving us
        # to infer it from a faulthandler stack. Only speaks when it is actually
        # slow, so this costs nothing on the normal path.
        _t0=time.perf_counter()
        try:
            regex=re.compile(regex, flags=flags)
        except ValueError as e:
            log.error('Regex Value compile problem ({};{})'.format(e,regex))
        except Exception as e:
            log.error('Regex compile problem ({};{})'.format(e,regex))
        _el=time.perf_counter()-_t0
        if _el>0.5:
            _p=kwargs.get('pattern_for') or ''
            log.warning("SLOW REGEX COMPILE: %.1fs for %s chars%s (ci=%s)",
                        _el, len(str(regex.pattern if hasattr(regex,'pattern')
                                    else regex)),
                        ' [%s]'%_p if _p else '', bool(caseinsensitive))
    return regex
class RegexDict(object):
    """This makes and stores all the regex's needed for A−Z+T (for now)"""
    """distinguish and interpret should only be set once, on boot"""
    """This should probably reference/store another class of regexs which
    would have strings and compiled versions?"""
    """This needs to output"""
    def nX(self,x,n):
        """Make a variable to find the nth occurrance of x
        Start by being clear which graphs count, and which don't.
        These should mutually exclude each other.
        n is the occurance to look for, e.g., C3 is n=3.
        """
        # log.info(f"Working with {self.sdict[x]}")
        if 'wd' in x:
            nxisfinal=True
            x=x.strip('wd')
        else:
            nxisfinal=False
        # log.info(f"Working with {x}={self.sdict[x]}")
        # log.info(f"Working with sdict keys={list(self.sdict)}")
        # Here I want to find anything that anyone might interpret as C or V
        # regardless of distinction prerferences and word location
        segtypes=['C','V']
        segrx={i:self.interpreted(i,evendistinguished=True) for i in segtypes}
        if x not in segtypes:
            log.error(f"Not sure what to do with x={x}")
            raise
        sin=segrx[x]
        segtypes.remove(x)
        sout=segrx[segtypes[0]] #unlist the other
        # log.info("Using segments in: {} out: {}".format(sin,sout))
            # log.error("in: {}".format(segmentsin))
            # log.error("out: {}".format(segmentsout))
        # for each of in/out, make a dict keyed by length, with value listing glyphs
        # with that length (automatically separate trigraphs, digraphs, etc)
        # Convert those value lists to a string of alternations, for each key
        #This needs to multiply as a unit, while getting each subpart separately:
        nocap={'nocapture':True}
        # one or more of the sout possiblities, be greedy
        oneS=group(group(sout, **nocap) + '*?' + group(sin, **nocap), **nocap)
        # log.info(f"oneS: {oneS}")
        #We need to keep each alternation set a unit, and keep all but last in \1
        if n-1:
            priors=group(oneS*(n-1), **nocap) #this is str mult., not regex 0+...
        else:
            priors=''
        # only this one (last) group should ever capture:
        # one or more of the sout possiblities, be greedy
        nS=group(priors + group(sout, **nocap) + '*?') + group(sin)
        if nxisfinal:
            nS=anchor(nS,anchorend=True)
        else: #anchor the begining, not the end:
            nS=anchor(nS)
            # nS='^(?:'+priors+'(?:'+sout+')*?)('+sin+')'
        # log.info(f"Compiling {x}{n} regex {nS}")
        self.setnXrx(x,n,nS)
    def update(self,t,check,value):
        """This splits a check into one or more occurrances of Sn where
        - S is C or V and
        - x is the nth occcurance of that segment type.
        These are used to replace last first, so changes cannot interfere with
        following changes (i.e., C1=C2 starts with C2)
        the regular expression (defined in nX, set in setnXrx) matches
        everything up to Sn, with Sn in the last group. Thus updating is done
        by substituting the new value for the last group, then adding the part
        after the match.
        """
        matches=[]
        tori=t
        for c in reversed(check.split('=')):
            # log.info("subbing {} for {} in {}, using {}".format(value,c,t,
            #                                             regexdict[c]))
            match=self.rx[c].search(t)
            # log.info(f"Checking with rx: {self.rx[c]}")
            if match:
                # log.info(f"{check} match to '{t}' found: {match} (Groups: {match.groups()})")
                matches.append(match.groups()[-1])
                # We need everything before the text to change to show up in a group
                t=match.expand('\\g<1>'+value)+t[match.end():]
                # log.info(match.expand('\\g<1>'+value)+t[match.end():])
                # log.info(t[:match.start(match.lastindex)]+match.expand(value)+t[match.end():])
        # log.info(f"List of matches found: {matches}")
        # log.info("updated {} > {}".format(tori,t))
        for match in matches:
            # once per polygraph per run: advice about settings, not news about
            # each form (611 lines in one log, audit 2026-12-03)
            if len(match)>1 and match not in _POLYGRAPH_NOTICED:
                _POLYGRAPH_NOTICED.add(match)
                log.info(_("NOTICE: ‘{match}’ was removed from this form. Remove it from the "
                    "polygraph settings once it is gone altogether.").format(match=match))
        return t
    def makegroup(self,x,**kwargs):
        """this makes (x|y) format from C+D+N, etc.,
        Distinctions should already be accounted for in the variable (x)
        length and compilation are managed in s"""
        # log.info(f"Making a regex group with kwargs {kwargs}")
        return s(self.glyphsforvariable(x),**kwargs)
    def glyphsforvariable(self,stype): #self.sdict
        """This returns a set of all the graphemes for a single group,
        stype: a capital symbolic representation of the group of letters,
                e.g., N for nasals, D for depressors, etc.
                -joined by '+' when added together (to make a larger set).
        This script does NOT distinguish between
        --location (final, non-final), (this should already be done)
        --what should be distinguished (this should already be done)
        --glyph length (polyn) (this is done later)
        """
        graphemeset=set()
        graphemevariables=stype.split('+')
        # Collect variables that are both given and in the dict:
        for x in set(self.sdict) & set(graphemevariables):
            # track that all given variables are used (or throw error):
            graphemeset|=set([i for i in self.sdict[x]])
            graphemevariables.remove(x)
        if graphemevariables:
            raise KeyError("stype {} leaves {}, which is duplicated or not in "
            "dict keys: {}".format(stype, graphemevariables, self.sdict.keys()))
        return graphemeset
    def interpretationsanitycheck(self,x):
        for i in self.interpret:
            if i in x and i != self.interpret[i]:
                raise ValueError(_("Syllable profile {} contains {}, which "
                "should be {} (according to your settings)"
                ).format(x,i,self.interpret[i]))
    def interpreted(self,x,**kwargs):
        """This fn expands C, or V into a regex matching all that should be
        interpreted as C, with an extra optional group for each new symbol.
        It strips 'wd' suffix, setting kwargs[final]=True when found."""
        """Linguistics Note: I'm assuming that if CG and CS should each be
        interpreted as C, the combo would be CGS, rather than CSG (due to
        sonority hierarchy). If this assumption fails, we should revisit this.
        Not sure what to do with order conflicts between 'VN' and 'Vː'; is there
        an orthographic convention for this?"""
        """Because the syllable profile analysis will have been simplified by
        the interpretation settings, here we return the regex to include all
        possible complexity."""
        output=x
        result=''
        kwargs['compile']=kwargs['word']=False
        if 'wd' in x:
            kwargs['final']=True
            x=x.strip('wd')
        if x in ['C','V']:
            basedone=False
            interplist=['NC','CG','CS','VV','VN'] #in this order!
            assert set(interplist) >= set(self.interpret) #error on new values
            for interp in interplist:
                if x in interp and self.interpret[interp] == x:
                    # log.info("complex interpretation! ({}={})".format(interp,x))
                    for i in interp:
                        """This works because of the ordering of interplist.
                        There is only one pre-C segment, then C, then G and/or S
                        """
                        if i in ['C','V'] and not basedone: #just do this once!
                                r=self.makegroup(
                                    self.undistinguished(i,**kwargs),
                                    **{**kwargs, 'compile': False,
                                                'nocapture': True})
                                if r in ['()','(?:)']: # empty, capturing or not
                                    # log.info(f"r is {r}, so returning empty")
                                    return r #don't add to nothing
                                # log.info(f"r is {r} {type(r)}; continuing")
                                result+=r
                                basedone=True
                        else: #get just this group
                            result+=self.makegroup(i, nocapture=True)
                            result+='?' # this group is optional in the regex
        if not result:
            result=self.makegroup(self.undistinguished(x,**kwargs), #final?
                                    **{**kwargs, 'compile': False,
                                                'nocapture': True})
        # log.info("returning {}".format(result))
        return result
    def undistinguished(self,variableset,**kwargs):
        """This function converts C or V (or others) into a variable
        representing each class that should be included, based on
        self.distinguished values and (non-)final position."""
        v_ori=variableset
        if kwargs.get('final'):
            for wd in self.distinguished(variableset,False,**kwargs):
                variableset+='+'+wd.replace('wd','')
        else:
            for x in self.distinguished(variableset,False,**kwargs):
                variableset+='+'+x
        # log.info("Returning {} for {} {}".format(variableset,v_ori,kwargs))
        return variableset
    def distinguished(self,x,value=True,**kwargs): #self.distinguish
        """This outputs a list of all segment types which are distinguished
        (from C or V) in the given position (or NOT distinguished,
        if value=False) —evidently, not including C or V."""
        if x == 'C':
            l=['G','N','S','D','ʔ']
            if kwargs.get('final'):
                l=[i+'wd' for i in l]
            dset=set(l)
        elif x == 'V':
            dset=set(['̀','ː'])
        else:
            dset=set()
        if not value and kwargs.get('evendistinguished'):
            return dset #use this to keep this script structure, but incl all
        dset&=set(self.distinguish) #limit dset to what is there, in case
        if value:
            return [i for i in dset if self.distinguish[i]]
        else:
            return [i for i in dset if not self.distinguish[i]]
    def setnXrx(self,s,n,nS):
        # These should always be all glyphs
        # log.info("Setting {}{} value {}".format(s,n,nS))
        self.rxuncompiled[s+str(n)]=nS
        self.rx[s+str(n)]=make(nS, compile=True)
    def setrx(self, c, crx, **kwargs):
        polyn=kwargs.get('polyn') #put this in the correct place
        if not crx or crx in ['()', '(?:)']: # empty, capturing or not
            return #don't make or store empty regexs; they match everywhere
        # log.info("Setting {} with {} value {}".format(c,polyn,crx))
        if len(c) == 1:
            setnesteddictval(self.rxuncompiled,crx,c,polyn)
            setnesteddictval(self.rx, make(crx, **{**kwargs,'compile':True}),
                            c, polyn)
        else:
            self.rxuncompiled[c]=crx
            self.rx[c]=make(crx, **{**kwargs,'compile':True})
    def getrx(self, c, **kwargs):
        if len(c) == 1:
            return self.rx[c][kwargs.get('polyn')]
        else:
            return self.rx[c]
    def getrxuncompiled(self, c, **kwargs):
        if len(c) == 1:
            return self.rxuncompiled[c][kwargs.get('polyn')]
        else:
            return self.rxuncompiled[c]
    def fromCV(self, CVs, **kwargs): #check, lang
        """CVs is a regex variable (regexCV), which may be a combination of
        specific glyphs and variables (e.g., 'C','V') in it. This should NOT
        contain characters in positions that are not distinguished!"""
        """It outputs a language specific regex (compiled if compile=True,
        whole word word=True)."""
        if type(CVs) is not str:
            log.error("regexCV is not string! ({})".format(CVs))
        self.interpretationsanitycheck(CVs)
        try:
            if kwargs.get('compile'):
                return self.getrx(CVs, **kwargs)
            else:
                return self.getrxuncompiled(CVs)
        except Exception as e:
            # log.info("Getrx Exception: {}".format(e))
            pass
        # log.info("No rx found in rxdict; making {}".format(CVs))
        CVs_ori=CVs
        regex=list()
        this='C'
        for wd in self.distinguished('C',True,final=True): #doesn't include C
            # If Xwd is distinguished, replace it now
            # log.info("{} in distinguishedTrueFinal for {}".format(wd,CVs))
            s=wd.replace('wd','')
            if s in CVs: #otherwise, waste and recursion
                CVs=re.sub(wd.replace('wd','$'),
                        #This should not be compiled:
                        self.makegroup(wd.replace('wd',''),
                                        polyn=kwargs.get('polyn')),
                                        CVs)
        # log.info("Replacing final distinguished (non-C): {}".format(CVs))
        for wd in self.distinguished('C',False,final=True): #sanity check only
            # log.info("{} in distinguishedFalseFinal for {}".format(wd,CVs))
            s=wd.replace('wd','')
            if s in CVs and CVs.endswith(s) and len(CVs)-1: #Don't object if len=1
                raise KeyError(_("CV profile {} ends with {}, which is not "
                            "distinguished there").format(CVs_ori,s))
        rxthis=self.interpreted('C',final=True, **kwargs)
        if rxthis: #confirm there are segments to find first
            CVs=re.sub('C$',rxthis,CVs)
        # else:
        #     log.error("No rxthis? ({}): {}".format(this,self.sdict))
        # log.info("Replacing final distinguished (C): {}".format(CVs))
        # At this point, all word final Consonant variables should be gone;
        # the following is for non-final distinguished consonants.
        for x in self.distinguished('C',True,final=False):
            # log.info("{} in distinguishedTrueNon-Finalfor {}".format(x,CVs))
            if x in CVs:
                CVs=re.sub(x,
                        # self.fromCV(x, causes recursion?
                        self.makegroup(x,
                        polyn=kwargs.get('polyn')), #Should not be compiled!
                        CVs)
                # log.info("Now {}".format(CVs))
        for x in self.distinguished('C',False,final=False): #sanity check only
            # log.info("{} in distinguishedFalseNon-Final for {}".format(x,CVs))
            if s in CVs and x in CVs and len(CVs)-1: #Don't object if len=1
                raise KeyError(_("CV profile {} contains {}, which is not "
                                "distinguished there").format(CVs_ori,x))
        # log.info("Replacing non-final distinguished (C): {}".format(CVs))
        # Only V and non-final C should be left at this point.
        for svar in ['C','V']: #no contrast for vowels word finally, as of now
            # interpreted never returns compiled
            rxthis=self.interpreted(svar,final=False, **kwargs)
            if rxthis: #confirm there are segments to find first
                CVs=re.sub(svar,rxthis,CVs)
            # else:
            #     log.error("No rxthis? ({}): {}".format(this,self.sdict))
        # log.info("Replacing other Cs and Vs: {}".format(CVs))
        CVs=re.sub(r'\)([^(?]+)\(',')(\\1)(',CVs) #this puts parens around everything
        # log.info('Going to compile {} into this regex : {}'.format(CVs_ori,CVs))
        kwargs.setdefault('pattern_for',CVs_ori) #DIAG: name the profile if slow
        self.setrx(CVs_ori, CVs, **kwargs)
        return self.getrx(CVs_ori, **kwargs)
    def uncapitalized(self,form):
        """`form` with each capital of a glyph written as the glyph ("This" →
        "this" where th is a glyph; Kent 2026-11-07). The capitals come from
        `capitals` (glyph -> set of capital forms: backend/core/casing.
        matching_capitals with the project's overrides), given by the caller;
        without it, `form` as it is.
          DONE ON THE FORM, NOT BY ADDING CAPITALS TO THE CLASS REGEXES:
        profileofform writes class letters into the string as it goes, and the
        capitals of v, n, s, g, d ARE class letters — a C regex matching 'V'
        would turn the V just written into C (CVC → CCC)."""
        capitals=getattr(self,'capitals',None)
        if not capitals or not form:
            return form
        rx=getattr(self,'_capitals_rx',None)
        if rx is None:
            glyphs={g for v in self.sdict.values() for g in v
                     if isinstance(g,str)}
            self._capital_glyph={}
            for g in glyphs:
                for c in capitals(g):
                    if c not in glyphs:  # a capital listed as its own letter stays one
                        self._capital_glyph.setdefault(c,g)
            if not self._capital_glyph:
                self._capitals_rx=False
                return form
            self._capitals_rx=rx=re.compile('|'.join(
                re.escape(c) for c in sorted(self._capital_glyph,
                                             key=len,reverse=True)))
        if rx is False:
            return form
        return rx.sub(lambda m:self._capital_glyph[m.group(0)],form)
    def profileofform(self,form,ps,diag=False):
        if not form or not ps:
            # log.info("Either no form ({}) or no ps ({}); returning".format(form,ps))
            return 'Invalid'
        profile=form=self.uncapitalized(form)
        classes=set(self.profilelegit) & set(self.rx)
        # ONE-SHOT class-set report (Kent 2026-08-28: en-x-cvprofile_MT coming
        # out all-C — CVC>CCC, CVCVC>CCCCC). Per-form diag is thousands of lines
        # over a database; the class set is the thing that actually explains it
        # and it is constant for the run, so say it once. Two failure shapes to
        # tell apart: 'V' MISSING from the set (setrx refuses an empty regex, so
        # a class with no glyphs silently vanishes — but that would leave the
        # vowel LITERAL, 'CaC', not 'CCC'), versus 'V' present but the C regex
        # matching vowels too, which is what CVC>CCC actually means and points
        # at the interpret settings feeding compileCVrxforsclass.
        if not getattr(self,'_logged_class_set',False):
            self._logged_class_set=True
            try:
                log.info("DIAG-classes: profileofform classes=%s | legit=%s | "
                         "rx keys=%s", sorted(classes),
                         sorted(self.profilelegit), sorted(self.rx))
                for s in sorted(classes):
                    try:
                        log.info("DIAG-classes: %s uncompiled=%r", s,
                                 self.rxuncompiled.get(s))
                    except Exception:
                        continue
            except Exception as e:
                log.info("DIAG-classes failed: %s", e)
        steps=[] # DIAG: (class, polyn, before>after) for each sub that changed it
        for polyn in range(4,0,-1): #find and sub longer forms first
            for s in classes:
                if polyn in self.rx[s]:
                    # log.info(f"Checking for {s} with {self.rx[s][polyn]}")
                    before=profile
                    profile=self.rx[s][polyn].sub(s,profile)
                    if diag and profile!=before:
                        steps.append("{}[{}]:{!r}>{!r}".format(s,polyn,before,profile))
        if diag:
            # Shows WHICH class regexes fired (and the legit∩rx class set) so a
            # form that loses its vowel — e.g. 'bie'→'CC' — is explainable: is 'V'
            # even in the class set? did a C-class polygraph eat the vowel digraph?
            log.info("DIAG-profileofform %r → %s | classes=%s | steps=%s",
                     form, profile, sorted(classes), steps or '(none)')
        # log.info(f"ready to return {formori}>{form}")
        return profile
    def segmentsofform(self,form):
        """Ordered [(substring, class)] segmentation of a form, longest-match at each
        position, using the SAME per-class polygraph patterns as profileofform (the
        `[0]` = all-lengths pattern per class). A char matching no class → (char,'?').
        Greedy, so it can diverge from profileofform on overlapping graphemes — the
        CALLER re-checks profileofform on any rebuilt form, so a bad segmentation only
        causes a refuse, never a corrupt commit. ''.join(cls) SHOULD equal
        profileofform(form); the caller logs any mismatch."""
        classes=set(self.profilelegit)&set(self.rx)
        spans=[] # (start, end, class)
        for s in classes:
            rx0=self.rx[s].get(0)
            if rx0 is None:
                continue
            for m in rx0.finditer(form):
                if m.group(0):
                    spans.append((m.start(),m.end(),s))
        segs=[]; i=0; n=len(form)
        while i<n:
            here=[sp for sp in spans if sp[0]==i]
            if here:
                st,en,s=max(here,key=lambda x:x[1]-x[0]) # longest match at i
                segs.append((form[st:en],s)); i=en
            else:
                segs.append((form[i],'?')); i+=1
        return segs
    def makeprofileforcheck(self,**kwargs):
        check=kwargs.get("check")
        replS='\\1'+kwargs.get("group")
        regexCV=str(kwargs.get("profile"))
        groupcomparison=kwargs.get("groupcomparison")
        if groupcomparison:
            log.info(f"going to make {check} profile for {kwargs.get('group')} "
                    f"and {groupcomparison}")
        else:
            groupcomparison='' #add to strings below
        for cvt in ['CxV','VxC','C','V']:
            if cvt in check:
                S=str(cvt).replace('x','')
                regexS='.*?'+S
                maxcount=countxiny(S, regexCV)
                break
        #don't compare CVs or VCs with each other (e.g., CV1xCV2):
        if 'x' in check and 'CxV' not in check and 'VxC' not in check:
            replScomp='\\1'+groupcomparison
            compared=False
            # log.info("Making regex for {} check with group {} and "
            # "comparison {} ({})".format(check,group,self.groupcomparison,replS))
        elif 'x' in check:
            replS=replS+groupcomparison
            compared=True #well, don't do two runs, in any case.
            # log.info("Making regex for {} check with group {} ({})"
            #         "".format(check,group,replS))
        for occurrence in reversed(range(maxcount)):
            occurrence+=1
            # log.info("S+str(occurrence): {}".format(S+str(occurrence)))
            # log.info("Check (less x): {}".format(check.replace('x','')))
            if S+str(occurrence) in check.replace('x',''):
                """Get the (n=occurrence) S, regardless of intervening
                non S..."""
                regS='^('+regexS*(occurrence-1)+'.*?)('+S+')'
                if 'x' in check and not compared:
                    regexCV=sub(regS,replScomp,regexCV, count=1)
                    compared=True
                else:
                    regexCV=sub(regS,replS,regexCV, count=1)
        """Final step: convert the CVx code to regex, and store in self."""
        return self.fromCV(regexCV,
                            word=True, compile=True, caseinsensitive=True)
    """These make regexs to manipulate syllable profile patterns"""
    def makeprofileregexs(self):
        """These are just to find (combinations of) variables in syllable
        profiles"""
        self.rx_profile={} #these look for profile variables
        sclassesC=['N','S','G','ʔ','D']
        o=["̀",'<','=','ː']
        for posC in ['^C','C$']:
            self.rx_profile[posC]=compile(posC)
        for c in self.distinguish:
            if 'wd' in c or c in o: # positive lookahead: word final
                self.rx_profile[c]=compile(c.strip('wd')+r'(?=\Z)')
            else: # negative lookahead: not word final
                self.rx_profile[c+'_']=compile(c+r'(?!\Z)')
        for cc in self.interpret:
            self.rx_profile[cc]=compile(cc) #no polygraphs here
    """These make rxs to find glyphs given a variable (C,V,N,G,S,etc), any
        or first, second, etc occurrance"""
    def makeglyphregex(self,c,**kwargs):
        """We are doing a few things here:
        1. regex to find all glyphs of a variable (n=0)>rx[v][0]
        2. regex to find glyphs of a variable with length=n>rx[v][n]
        3. regex to find the nth occurance of a variable (e.g., C3) >rx[Cn]
        All of these should respect interpret/distinguish and finality!
        """
        for pn in range(4,-1,-1):
            # log.info(f"Trying pn {pn} for {c}; final={kwargs.get('final')}")
            kwargs['polyn']=pn
            try:
                self.setrx(c,self.interpreted(c,
                                **kwargs), #limit glyphs in interpreted
                                **kwargs) #store in correct place
            except TypeError as e:
                log.error("{}({}): {}".format(c,pn,self.rx[c]))
                raise
        # log.info(f"compileCVrxforsclass {c} RXs: {self.rx[c]}")
        # log.info("Looking for sclass {} in {}".format(c,self.sdict))
        #this next bit is needed to replace just one segment (e.g., C3 or V2)
        if c in ['C','V']:
            for n in range(1,7): #just the Nth C or V, no polygraph distinction
                self.nX(c,n) #no polygraphs here
        # log.info(f"makeglyphregexs self.rx: {self.rx}")
    def makeglyphregexs(self):
        todo=['C','V','Cwd']+[k for k in self.distinguish if self.distinguish[k]
                                and k.strip('wd') in self.sdict #key there
                                and self.sdict[k.strip('wd')] #value there
                                ]
        notdo=set(self.sdict)-set(todo)
        log.info(f"Going to make rxs for {todo}; not doing {notdo}")
        for c in todo:
            self.makeglyphregex(c)
    def __init__(self,**kwargs):
        super(object, self).__init__()
        self.count=0
        """At some point, I should think about distinguishing interpretation of
        VV as V, V:, or VV depending on V1=V2 or V1≠V2."""
        #distinguish,interpret,sdict,profilelegit,invalidchars,profilesegments
        for k in kwargs:
            setattr(self,k,kwargs[k])
        self.rx={} #This holds rx's keyed by variable to find all glyphs.
        self.rxuncompiled={} #uncompiled versions
        self.makeprofileregexs()
        self.makeglyphregexs()
if __name__ == '__main__':
    x="ne [pas] ˥plai're, (ne pas) ˧agréer, ne pas\n][  .!=(),'/?:;+*][. /?*:;|,\"><'‘’"
    i=id(x)
    print(x,i,"end")
    rgx='(ne pas) agréer'
    ts=['bobongo','bobingo']
    check='V1=V2=V3'
    value='a'
    sdict={'D': ['gh', 'bb', 'dd', 'gg', 'gu', 'mb', 'nd', 'dw', 'gw', 'zl',
                'b', 'B', 'd', 'g', 'j', 'v', 'z'],
            'C': ['ckw', 'thw', 'tch', 'cc', 'pp', 'pt', 'tt', 'ck', 'qu', 'tw',
                'kw', 'ch', 'ph', 'sh', 'hh', 'ff', 'sc', 'ss', 'th', 'sw',
                'hw', 'ts', 'sl', 'p', 'P', 't', 'c', 'k', 'q', 'f', 's', 'x',
                'h'],
            'G': ['yw', 'y', 'w'],
            'N': ['mm', 'ny', 'gn', 'nn', 'nw', 'm', 'n'],
            'S': ['rh', 'wh', 'll', 'rr', 'lw', 'rw', 'l', 'r'],
            'ʔ': ["'"],
            'V': ['ou', 'ei', 'ai', 'yi', 'ea', 'ay', 'ee', 'ey', 'ie', 'oa',
                'oo', 'ow', 'ue', 'oe', 'au', 'oi', 'eau', 'a', 'e', 'i', 'o',
                'u', 'I', 'O', 'é'],
            '̀': [], 'ː': [], '=': ['-'], '<': []}
    distinguish={
                    'G': False, 'Gwd': False,
                    'S': False, 'Swd': False,
                    'D': False, 'Dwd': False,
                    'N': False, 'Nwd': True,
                    'ʔ': False, 'ʔwd': False,
                    '<': True, '=': True,
                    '̀': False, 'ː': False}
    interpret={'NC': 'C',
                'CG': 'C',
                'CS': 'C',
                'VV': 'VV',
                'VN': 'VN'}
    invalidchars=[' ','...',')','(<field type="tone"><form lang="gnd"><text>'] #multiple characters not working.
    invalidregex=r'( |\.|,|\)|\()+'
    # self.profilelegit=['#','̃','C','N','G','S','V','o'] #In 'alphabetical' order
    profilelegit=['̃','N','G','S','D','C','Ṽ','V','ʔ','ː',"̀",'=','<'] #'alphabetical' order (had '#'?)
    profilesegments=['N','G','S','D','C','V','ʔ']
    d=RegexDict(distinguish=distinguish,
                interpret=interpret,
                sdict=sdict,
                invalidchars=invalidchars,
                profilelegit=profilelegit,
                profilesegments=profilesegments
    )
    log.info(f"{d.distinguish=}")
    log.info(f"{d.sdict=}")
    log.info(f"{d.glyphsforvariable('C+D')=}")
    # exit()
    log.info(f"{d.interpret=}")
    log.info("distinguished Final (True): {}".format(d.distinguished('C',True,final=True)))
    log.info("distinguished Final (False): {}".format(d.distinguished('C',False,final=True)))
    log.info("distinguished (True): {}".format(d.distinguished('C',True,final=False)))
    log.info("distinguished (False): {}".format(d.distinguished('C',False,final=False)))
    log.info(f"{d.fromCV('CVCV',compile=False)}")
    log.info(f"{d.rxuncompiled['C2']}")
    log.info(f"{d.rxuncompiled['V2']}")
    f='phyeimaka'
    for i in range(4):
        f=d.update(f,'V2','ɨ')
        log.info(f'V2: {f}')# for CVs in ['C'+str(i) for i in range(1,6)]:
    for i in range(6):
        f=d.update(f,'C2','bh')
        log.info(f'C2: {f}')
    # for CVs in ['C'+str(i) for i in range(1,6)]:
    # # [
    # # 'CVCVC','CVCV','CVCVS','CVCCVC','CVCCCVC','CACV','CACCVC','CVC'
    # # # 'CaNCVC',
    # # # 'CaCV','CaCVʔ',
    # # # 'CaCVS','CaGVC'
    # # ]:
    #     # print(d.rxuncompiled[CVs])
    #     print('\n'+CVs,'\t(not)')
    #     # r=d.fromCV(CVs, word=True, compile=True, caseinsensitive=True)
    #     r=d.rx[CVs]
    #     for w in [
    #         # 'bambat','wambut','wambat',
    #         # 'bablat','wabwut','wablwat','wabwlat',
    #         # 'babat','wawut','walat',
    #         'no', 'non', 'bon', 'bono', 'bonopo', 'bogon', 'bogono',
    #         'nonomon', 'pokemon', 'mblano', 'mbwana', 'mpsyaka'
    #         # "pa'at",'wapput','nappall',
    #         # 'bamban','wambun','wama',
    #         # 'bambay','wambuy','waya',
    #         # 'bambal','wambul','wala','wal',
    #         # 'wat','tat','taw','lat'
    #             ]:
    #         # print(type(r),r)
    #         if bool(r.match(w)):
    #             print(w,'>',d.update(w,CVs,'B'))
    #         else:
    #             print('\t'+w)#,r.match(w))
