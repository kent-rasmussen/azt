# coding=UTF-8
"""Mixin for group/category management operations on linguistic data.
Provides methods for creating, renaming, and reassigning groups without
pulling in sort presentation, verification UI, or check navigation."""
from utilities import logsetup
from utilities.error_handler import notify_error as ErrorNotice
from utilities.i18n import _
from backend.core import samesort
from backend.core import locations

log=logsetup.getlog(__name__)

class Categories:
    def get_check(self):
        return self.program.params.check()
    def get_ps(self):
        return self.program.slices.ps()
    def get_profile(self):
        return self.program.slices.profile()
    def get_ftype(self):
        return self.program.params.ftype()
    def verification_ftype(self,check=None):
        """The form named in a verification field, '<profile> <ftype>
        verification'. A tone frame's codes go under the frame's OWN field
        (Kent, 2026-10-13, D1: "use T.location.ftype as a key there"); every
        other check uses the form being worked on. NB the profile half is
        still the current slice's, read under the global form, until tone
        form switching returns."""
        cvt=getattr(self.program.params,'cvt',None)
        if cvt and cvt()=='T':
            check=check or self.program.params.check()
            toneframes=getattr(self.program,'toneframes',None) or {}
            frames=toneframes.get(self.program.slices.ps()) or {}
            frame=frames.get(check)
            if frame:
                return frame.get('field') or 'lc'
        return self.program.params.ftype()
    # POOLED SORTING (agenda cross_profile_segmental_sort.md, stage 3; Kent 2026-11-25): one LOCATION
    # ('#C', 'C#', 'V2#C' — backend/core/locations.py) sorted across profiles, and across ps when the ps
    # setting is 'All'. Nothing new is stored: each word keeps its group under ITS OWN check name, and
    # its verification under ITS OWN profile. These turn the page's (check, profile) into the word's.
    # Inert until the sort-page setting sets program.sorting_pooled (stage 5).
    def pooled_location(self,check=None,profile=None):
        """The location the page sorts, when sorting pooled; None when one profile at a time (or for
        tone/syllables, which never pool here)."""
        if not getattr(self.program,'sorting_pooled',False):
            return None
        if getattr(self,'cvt',None) not in ('C','V'):
            return None
        return locations.check_location(profile or self.program.slices.profile(),
                                        check or self.program.params.check())
    def pool_ps(self,ps=None):
        """pools.ALL when all ps sort together, else `ps` (an item's own, e.g. a
        letter-page row's) or the current ps."""
        from backend.core import pools
        return (pools.ALL if getattr(self.program,'sorting_all_ps',False)
                else (ps or self.program.slices.ps()))
    def word_slot(self,sense,check,profile):
        """(check, profile) to read/write for `sense`: the page's, unless sorting pooled — then the
        check that sorts the pool's location in the word's OWN confirmed profile (CVCVC's C3 for C#)."""
        loc=self.pooled_location(check,profile)
        if not loc:
            return check,profile
        ftype=self.program.params.ftype()
        own=sense.cvprofilevalue(ftype)
        if (not own or own=='Invalid') and hasattr(sense,'primitives'):
            # no profile yet: its CLASS ('C1C'), whose checks are its locations
            # (Kent 2026-12-03/04: edge pools without a profile)
            own=locations.class_name(*sense.primitives(ftype))
        mine=[c for c,l in locations.pool_checks(own or '').items() if l==loc]
        if len(mine)!=1:
            log.info("pooled %s: sense %s (profile %r) has no check there; using %s/%s",
                     loc,getattr(sense,'id','?'),own,check,profile)
            return check,profile
        return mine[0],own
    def pool_members(self,check=None,profile=None,ps=None):
        """[(ps, profile, check)] of the pool the page sorts; [] when not pooled. `ps`: the
        pool's category when it isn't the page's (a letter-page row from another ps)."""
        loc=self.pooled_location(check,profile)
        if not loc:
            return []
        from backend.core import pools
        bysense=getattr(self.program.slices,'_profilesbysense',None)
        if bysense is None: #no slice data: only what status has seen
            return pools.members(self.program.status,self.cvt,loc,ps=self.pool_ps(ps))
        out=pools.members_from_profiles(bysense,loc,ps=self.pool_ps(ps))
        # …and the words with NO profile yet, by class, at the edges their class
        # settles (Kent 2026-12-03/04): member (ps, 'C1C', '#C').
        if loc in locations.EDGES and hasattr(self.program.slices,'class_senses'):
            want=self.pool_ps(ps)
            for p in sorted(k for k,v in bysense.items() if isinstance(v,dict)):
                if want!=pools.ALL and p!=want:
                    continue
                for cls,senses in sorted(self.program.slices.class_senses(p).items()):
                    if senses and loc in locations.class_locations(cls):
                        out.append((p,cls,loc))
        return out
    def pool_senses_in_group(self,group,check=None,profile=None,ps=None):
        """Senses in `group` across the pool, each by its own check, within its own slice; None when
        not pooled (callers then use their slice as before)."""
        members=self.pool_members(check,profile,ps)
        if not members:
            return None
        # Each member's OWN slice, not inslice(getsensesingroup(...)): that scanned the whole lexicon
        # once per member, per group, on every recount (updatecounts after each click) — seconds per
        # word on a pool of 20+ profiles (Kent 2026-11-30: "presentation of the next item seems slow").
        out=[]
        for ps,p,c in members:
            out+=[s for s in self.program.slices.senses(ps=ps,profile=p)
                  if self.getitemgroup(s,c)==str(group)]
        return out
    def log_pool(self,what,senses,check=None,profile=None):
        """Log which profiles a pooled page's words come from ('CVC 30, CVCV 6')."""
        loc=self.pooled_location(check,profile)
        if not loc:
            return
        ftype=self.program.params.ftype()
        counts={}
        for s in senses or ():
            p=s.cvprofilevalue(ftype) or '?'
            counts[p]=counts.get(p,0)+1
        log.info("Pooled %s %s: %d word(s) from %s; pool %s",loc,what,
                 sum(counts.values()),
                 ', '.join('{} {}'.format(p,n) for p,n in
                            sorted(counts.items(),key=lambda x:-x[1])) or 'none',
                 self.pool_members(check,profile))
    def reconcile_pool(self,check=None,profile=None):
        """Once per member, before a pool is worked (pools.plan_pooling; Kent 2026-11-25): integer
        groups that collide across members are renamed apart, in LIFT (each word's own annotation and
        verification code) and in that member's status node; a NAMED group found in two or more members
        was verified apart, so it is unverified (heard once, pooled — which also takes it back out of
        macrosort, which only takes verified groups). Members are then marked so this runs once.
        Returns (renames, unverify) for the log; ({}, {}) when not pooled or nothing to do."""
        members=self.pool_members(check,profile)
        if not members:
            return {},{}
        from backend.core import pools
        st=self.program.status
        nodes={m:st.node(cvt=self.cvt,ps=m[0],profile=m[1],check=m[2],_member=True)
                for m in members}
        # A WORD'S ONLY VOWEL, WORD-FINAL (CV, CCV …) moved from V1#C to V# (Kent
        # 2026-12-03). Its mark (True, before marks named their location) says it
        # was reconciled into V1#C, not this pool: clear it once, so it JOINS this
        # one as a newcomer (ints renamed apart, its named groups heard again).
        # Marks set from now on name the location, so this never repeats.
        for (ps,p,c),n in nodes.items():
            red=locations.reduce(p) or ''
            if (n.get(pools.MARK) is True and c=='V1' and red.count('V')==1
                    and red.endswith('V')):
                log.info("Pooling: %s %s V1 was reconciled into V1#C; joining %s afresh",
                         ps,p,self.pooled_location(check,profile))
                n[pools.MARK]=False
        vftype=self.verification_ftype()
        for m,n in nodes.items():
            if locations.CLASS.match(m[1]):
                self.refresh_class_node(m,n,vftype)
        renames,unverify,mark=pools.plan_pooling(list(nodes.items()))
        def words(m,group):
            ps,p,c=m
            return self.program.slices.inslice(self.getsensesingroup(c,group),ps=ps,profile=p)
        for m,table in renames.items():
            ps,p,c=m
            for old,new in table.items():
                for s in words(m,old):
                    was=self.verificationcode(check=c,group=old) in self.segverification(s,p,vftype)
                    self.setitemgroup(s,c,new)
                    if was:
                        self.modverification(s,p,c,self.verificationcode(check=c,group=new))
                st.renamegroup(old,new,cvt=self.cvt,ps=ps,profile=p,check=c,_member=True)
        for g,ms in unverify.items():
            for m in ms:
                for s in words(m,g):
                    self.modverification(s,m[1],m[2]) #its code goes
                pools.set_done(g,False,[nodes[m]])
        loc=self.pooled_location(check,profile)
        for m in mark:
            nodes[m][pools.MARK]=loc or True # the pool it was reconciled into
        if renames or unverify:
            log.info("Pooling %s (%s; new members %s): renamed %s; unverified (to hear "
                     "pooled) %s", self.pooled_location(check,profile),
                     'joining' if len(mark)<len(members) else 'forming',
                     mark,renames,unverify)
            self.maybewrite()
        if mark:
            st.store()
        return renames,unverify
    def refresh_class_node(self,member,node,vftype=None):
        """A class member's status node ((ps, 'C1C', '#C'): words with no profile yet)
        from LIFT: its groups (the words' groups at the location), done (groups every
        word of which carries the pool code), tosort (a word with no group there).
        The status rebuild covers profiles only, so this runs when a pool starts."""
        ps,cls,loc=member
        vftype=vftype or self.verification_ftype()
        senses=self.program.slices.senses(ps=ps,profile=cls)
        bygroup={}
        tosort=False
        for s in senses:
            g=self.getitemgroup(s,loc)
            if g in ('',None,'None'):
                tosort=True
            else:
                bygroup.setdefault(g,[]).append(s)
        node['groups']=sorted(bygroup)
        node['done']=[g for g,ss in sorted(bygroup.items())
                      if all('{}={}'.format(loc,g) in self.segverification(s,cls,vftype)
                             for s in ss)]
        node['tosort']=tosort
        return node
    def getsensesincheckgroup(self,**kwargs):
        check=kwargs.get('check',self.program.params.check())
        group=kwargs.get('group',self.program.status.group())
        return self.getsensesingroup(check, group)
    def rmverification(self,sense,profile,check):
        self.modverification(sense,profile,check)
    def modverification(self,sense,profile,check,add=None):
        """
        'add' here should be a single compiled 'check=group' code
        These fns all take value kwarg, with a default lang generated there
        This and other methods should be making this:
        field type="CVCVC lc verification">
                <form lang="{xyz}-x-py">
                    <text>['V1=ə', …
        # This could all be moved to operate on sense.fields[key]...
        # Would require pushing down protections for string values, and probably
        # making a class for verification nodes
        """
        added=None
        assert not add or check in add
        pooled=self.pooled_checks(check) if add else () #before add is consumed below
        vftype=self.verification_ftype(check)
        values=self.segverification(sense,profile,vftype) #always returns list
        if add and not values:
            v=self.segverification(sense,profile,vftype,
                        value=locations.sync_location_codes(profile,[add],pooled))
            return #if more complex, continue
        # EXACT match on the check part, not a substring one. A verification
        # code is '<check>=<group>', split on the LAST '=' because checks are
        # themselves compound ('C1=C2=C3'). Using `in` here meant the SHORTER
        # check matched the LONGER sibling's code — verifying under 'C1=C2'
        # found both 'C1=C2=NA' and 'C1=C2=C3=NA', replaced the first, set
        # add=None, and then fell into the remove branch for the second. So
        # every pass over 'C1=C2' silently DELETED 'C1=C2=C3's verification,
        # and the two checks unverified each other forever: the field screen
        # cycled "Tous les groupes … sont vérifiés et distincts!" through
        # C1=C2=C3 → C1=C2 → C1=C2=C3 → … (Kent 2026-07-31). Most visible on
        # NA, whose membership overlaps heavily across an '=' check and its
        # compound siblings.
        for code in [i for i in values if '='.join(i.split('=')[:-1])==check]:
            #look for a code for the *whole* current check, replace or remove.
            if add:
                if add != code:
                    log.info(f"Switching {add} for {code} in {profile} {sense.id}")
                    values[values.index(code)]=add
                    added=add
                add=None #only once, not also below
            else:
                values.remove(code) #covered in the above
        if add: #i.e., still, after switching out current values for changes
            values.append(add)
            added=add
        v=self.segverification(sense,profile,vftype,
                        value=locations.sync_location_codes(profile,values,pooled))
    def pooled_checks(self,check):
        """[check] when verification is being done POOLED (a location across profiles), so its
        location code is written beside the check code (locations.sync_location_codes); () when
        sorting one profile at a time. Nothing sorts pooled yet: the sort-page setting
        ("groups of profiles" / "single profiles") sets program.sorting_pooled when it is built."""
        return (check,) if getattr(self.program,'sorting_pooled',False) else ()
    def segverification(self,sense,profile,vftype,value=None):
        """A word's segmental verification list for `profile` (with `value`: set it).
        A profile CLASS ('C1C') here is a word with no profile yet in the edge pools
        (Kent 2026-12-03/04): its codes are its pool codes for the class's locations
        (Sense.classverification) — never the σ sort's '<class> <ftype> verification'
        field, which σ reads through verificationtextvalue as before."""
        if (getattr(self,'cvt',None) in ('C','V')
                and locations.CLASS.match(profile or '')):
            return sense.classverification(profile,vftype,value=value)
        return sense.verificationtextvalue(profile,vftype,value=value)
    def confirmverificationgroup(self,sense,profile,check):
        """This does the one field storing a list of verified values
        for all checks"""
        """This results in NO group change where a group hasn't been confirmed!
        """
        log.info(_("Confirming that current group and verification code match "
                    "before making changes."))
        annogroup=self.getitemgroup(sense,check) #Segment or Tone
        vftype=self.verification_ftype(check)
        vals=self.segverification(sense,profile,vftype)
        # EXACT check match, for the same reason as modverification above.
        # The old `if check in i` was justified by "V1 must match V1=V2, if
        # present" — which is exactly backwards: a code's check part is
        # everything before the LAST '=', so 'V1' and 'V1=V2' are different
        # checks with different groups, and conflating them is what let one
        # unverify the other. The collision needs two checks where one name is a
        # PREFIX of the other ('C1=C2' alongside 'C1=C2=C3'); NA is where it
        # showed, because an NA code's check part is compound whenever the check
        # is (Kent 2026-07-31: "x=y=NA is NECESSARILY a compound check").
        curvalues=[i.split('=')[-1]  #last (value), if multiple
                    for i in vals
                    if '='.join(i.split('=')[:-1])==check]
        nvals=len(set(curvalues))
        if nvals == 1:
            curvalue=curvalues[0]
        elif nvals >1:
            log.error("Too many values for verification node; fix this!"
                        " ({}; {}; {})".format(curvalues,vals,sense.id))
            curvalue=None
        elif nvals == 0:
            log.error("No values for verification node! ({})"
                        "".format(vals))
            curvalue=None
        if curvalue == annogroup: #only update if starting w/ same value
            return True
        elif not curvalue:
            log.error("Problem updating verification; current "
                        "value not there (should be {})"
                        "".format(annogroup))
        else: #not sure what to do here; maybe  throw bigger error?
            log.error("Problem updating verification; current "
                        "value ({}) is there, but not the same as "
                        "current sort group ({})."
                        "".format(curvalue, annogroup))
    def marksortgroup(self,sense,group,**kwargs):
        """Sort `sense` into `group` — and every sense in its sameSort set with
        it, so each member keeps its own copy (backend/core/samesort.py). The
        once-per-call parts (write, thread bookkeeping) run once, on `sense`."""
        once=('write','thread_name')
        for other in samesort.members(self.program,sense)[1:]:
            self._marksortgroup(other,group,
                                **{k:v for k,v in kwargs.items() if k not in once})
        return self._marksortgroup(sense,group,**kwargs)
    def _marksortgroup(self,sense,group,**kwargs):
        check=kwargs.get('check',self.program.params.check())
        profile=kwargs.get('profile',self.program.slices.profile())
        page_check=check
        check,profile=self.word_slot(sense,check,profile) #its own, when pooled
        if check!=page_check: #pooled: the page's cached example/count is stale too
            self.program.examples.clear_cache(**{**kwargs,'group':group,
                                                'check':page_check})
        nocheck=kwargs.get('nocheck',False)
        if kwargs.get('updateverification'):
            add=self.verificationcode(check=check,group=group)
            noconfirmation=True #Should test w/wo this; time difference?
            if noconfirmation or self.confirmverificationgroup(sense, profile,
                                                                check):
                self.modverification(sense,profile,check,add)
        else: #unless specifically doing otherwise, marking should unverify:
            self.rmverification(sense,profile,check)
        self.setitemgroup(sense,check,group)
        # A SKIP HAS TO ACTUALLY UN-SORT THE WORD. Skip wrote the parking group
        # 'NA' into the sort annotation and nothing else, which left the word
        # still carrying its CONFIRMED …-x-cvprofile — and that is what slicing
        # and verification read, so the word remained a verified member of the
        # profile it had just been skipped out of. The only observable effect
        # was the Task-2 board drawing the cell unsorted (sorting_engine.py:1337
        # reads this annotation), i.e. a visible contradiction with no
        # substance: "essentially did nothing" (Kent 2026-09-02, from a
        # deliberate skip on a CV word that stayed lc=CV verified). NA is
        # documented as PARKING — "NA parks unsortable words" (alphabet.py:333),
        # "not this one now… so it comes back" (sorting_engine.py:1489) — and
        # neither held, because nothing thought the word had left.
        #   Only the confirmed profile is cleared. The leftover 'lc=<profile>'
        # codes in the whole-word / profile-class verification fields are
        # DELIBERATELY left alone (Kent's call): they are indistinguishable from
        # the leftover verification any re-profiled word carries, which the
        # design already acknowledges, and clearing them means hunting every
        # field that records the same code.
        #   Same write the verify path uses for an unverified group
        # (sorting_engine.py:326, `group if verified else False`).
        if group=='NA' and getattr(self,'cvt',None)=='σ':
            ftype=self.program.params.ftype()
            if check==ftype:
                sense.cvprofilevalue(ftype,False)
        # This group's membership just changed, so the cached example nodes for
        # it are stale. removeitemfromgroup has always cleared the cache; ADDING
        # never did, so ExampleDict.getexample kept serving the prefetched
        # node list and every group's button under-counted by however many words
        # had been sorted into it since boot — 76 where a recompute said 84,
        # 3 where it said 4 (Kent's DIAG, 2026-08-24). `group` is positional
        # here, so put it in the kwargs the code is built from, exactly as
        # getexample does.
        self.program.examples.clear_cache(**{**kwargs,'group':group,
                                            'check':check})
        if not nocheck:
            newgroup=self.getitemgroup(sense,check)
            if newgroup != group:
                log.error("Field addition failed! LIFT says {new}, not {old}.".format(
                                                    new=newgroup,old=group))
        if kwargs.get('updateforms'):
            # THE DRIFT DETECTOR IS GONE BECAUSE THE DRIFT IS (2026-09-29).
            # This raised "{ftype} differs from {pftype}; this is a problem!"
            # when the task's own ftype copy disagreed with the global —
            # a modal, mid-write, telling the user about an internal
            # inconsistency they could do nothing about. It existed because
            # ftype was stored twice. There is one owner now,
            # `params.ftype()`, so there is no second value to differ from
            # and the comparison could only ever be False.
            self.updateformtoannotations(sense,check)
        if not kwargs.get('not_sorting'): #default is sorting
            #This unverifies without updateverification=True. Coerce to a real
            #bool: kwargs.get(...) returns None when the key is absent (the
            #normal sorting case), and status.update() compares `verified ==
            #False` exactly — None matches neither branch, so the group would
            #never leave 'done' (e.g. verify a word out, then sort it back in:
            #the group stayed verified and maybesort reported "all done").
            self.marksorted(sense,group,bool(kwargs.get('updateverification')))
        if kwargs.get('write'):
            self.maybewrite() #Not iterated over.
        if kwargs.get('thread_name'):
            self.untrack_thread(kwargs.get('thread_name'))
        if not nocheck:
            return newgroup
    def removeitemfromgroup(self,item,**kwargs):
        """Take `item` out of its group, with every sense in its sameSort set
        (see marksortgroup); the write happens once, on `item`."""
        for other in samesort.members(self.program,item)[1:]:
            self._removeitemfromgroup(other,**{**kwargs,'write':False})
        return self._removeitemfromgroup(item,**kwargs)
    def _removeitemfromgroup(self,item,**kwargs):
        # An explicit None means "the current one" (resort passes check=None and
        # profile=None off a group button): drop them, or .get(key, default)
        # returns the None — "Unsort item … from None=ei", then a cache key with
        # None in it (TypeError in alphabet.verificationcode).
        kwargs={k:v for k,v in kwargs.items() if v is not None}
        #leave these in kwargs for use below:
        check=kwargs.get('check',self.program.params.check())
        group=kwargs.get('group',self.program.status.group())
        if self.pooled_location(check,kwargs.get('profile')):
            # the page's cached example/count for the group is stale too
            self.program.examples.clear_cache(**{**kwargs,'group':group,'check':check})
            # its own check, and its own verification field (profile, below)
            check,kwargs['profile']=self.word_slot(item,check,
                        kwargs.get('profile') or self.program.slices.profile())
        write=kwargs.pop('write',True) #avoid duplicate
        sorting=kwargs.get('sorting',True) #Default to verify button
        # From a verify page, "verify row dropped (why): …" already records it
        (log.debug if sorting else log.info)(
            _("Removing sense {id} from subcheck {group}").format(id=item.id,group=group))
        #This should only *mod* if already there
        # check and group go positionally; passing them in kwargs too raised
        # "got multiple values for argument 'group'" (resort, 2026-11-25)
        self.setitemgroup(item,check,'',**{k:v for k,v in kwargs.items()
                                            if k not in ('check','group')})
        tgroups=self.getitemgroup(item,check)
        # A success echoes "Removing sense …" above; only a failure is logged.
        if tgroups in [[],'',[''],None]:
            pass
        elif len(tgroups) == 1:
            tgroup=tgroups[0]
            log.error("Field removal failed! LIFT says '{}', != []."
                                                            "".format(tgroup))
        elif len(tgroups) > 1:
            log.error("Found {} tone values: {}; Fix this!"
                                            "".format(len(tgroups),tgroups))
            return
        rm=self.verificationcode(check=check,group=group)
        profile=kwargs.get('profile',self.program.slices.profile())
        vftype=self.verification_ftype(check)
        # (through segverification: a class row is a word with no profile yet)
        left=self.segverification(item,profile,vftype)
        if rm in left:
            left=[c for c in left if c!=rm]
            self.segverification(item,profile,vftype,value=left)
        # its location code goes with it (locations.with_location_codes)
        synced=locations.sync_location_codes(profile,left)
        if synced!=left:
            self.segverification(item,profile,vftype,value=synced)
        self.program.status.last('sort',update=True)
        self.program.examples.clear_cache(**kwargs) #anything should still be in kwargs
        if write:
            self.maybewrite()
        if sorting:
            self.program.status.marksensetosort(item)
    def add_int_group(self,macrosort=False):
        log.info("Adding a new group!")
        if macrosort:
            groups=self.program.alphabet.glyphs()
        else:
            groups=self.program.status.groups(wsorted=True)
        values=[int(i) for i in groups if i.isdigit()]+[0] #in case none
        newgroup=max(values)+1
        groups.append(str(newgroup))
        if not macrosort: #for macrosort, marksortgroup does this
            log.debug(f"add_int_group status.groups: {self.program.status.groups(wsorted=True)}")
            self.program.status.groups(groups,wsorted=True)
            log.debug(f"add_int_group status.groups: {self.program.status.groups(wsorted=True)}")
            self.program.status.store()
        log.info("Groups (appended): {groups}".format(groups=groups))
        return str(newgroup)
    def add_named_group(self,name):
        """A new sort group named `name` (a letter already decided, from the sort
        page's 'Other …' menu; Kent 2026-12-03), as add_int_group adds a number."""
        groups=self.program.status.groups(wsorted=True)
        if name not in groups:
            groups.append(name)
            self.program.status.groups(groups,wsorted=True)
            self.program.status.store()
        log.info("New group named ‘%s’ (an existing letter)",name)
        return name
    def rename_group(self,x,y,updatestatus=True):
        # Read 'verified' BEFORE the work: the status reload inside it culls
        # done to the groups it finds, which by then are named y, so x was
        # dropped and the rename found nothing to carry over (2026-10-13).
        was_verified=x in self.program.status.verified()
        for _progress in self.updatebygroupsense(x,y,
                                updatestatus=updatestatus,
                                updateforms=True):
            pass  # consume generator synchronously
        if updatestatus:
            self.program.settings.reloadstatusdata_cleanup()
        v=[g for g in self.program.status.verified() if g not in (x,y)]
        if was_verified:
            log.info("Carrying verification over: {old}>{new}".format(
                                                                old=x, new=y))
            v.append(y)
        self.program.status.verified(g=v)
    def rename_group_verification(self,x,y,**kwargs):
        v=self.program.status.verified(**kwargs)
        if x in v:
            log.info("Found verified value to change: {old}>{new}".format(old=x, new=y))
            v.remove(x)
            v.append(y)
            self.program.status.verified(g=v,**kwargs)
    def _pooled_done_snapshot(self,check,profile):
        """Verified pool groups right now (pooled only; else None)."""
        if not self.pool_members(check,profile):
            return None
        try:
            return set(self.program.status.node(check=check,profile=profile)['done'])
        except Exception:
            return None
    def _log_lost_verification(self,before,check,profile,x,y):
        """DIAG (Kent 2026-12-01: "I join two groups, and am immediately asked to
        verify some unrelated group"). The reload after a join rebuilds 'done'
        from LIFT codes; a group verified before it and not after has a word
        WITHOUT its code. Name those words, per member, so the cause shows."""
        if not before:
            return
        try:
            after=set(self.program.status.node(check=check,profile=profile)['done'])
        except Exception as e:
            log.info("lost-verification check skipped: %s",e)
            return
        lost=sorted(before-after-{x,y})
        if not lost:
            return
        vftype=self.verification_ftype(check)
        ftype=self.program.params.ftype()
        dbidx=getattr(self.program.db,'sensesbyps_profile',{})
        st=self.program.status
        try: # what the rebuild itself computes, right now
            lift_done=self.program.db.verified_groups_by_ps_profile(ftype)
        except Exception as e:
            lift_done={}
            log.info("lost-verification: verified_groups unavailable: %s",e)
        for g in lost:
            missing=[]
            nodes=[] # members whose STORED node has g but not as done
            for ps,p,c in self.pool_members(check,profile):
                code=self.verificationcode(check=c,group=g)
                for s in self.program.slices.senses(ps=ps,profile=p):
                    if (self.getitemgroup(s,c)==g
                            and code not in self.segverification(s,p,vftype)):
                        missing.append((p,c,getattr(s,'id','?'),
                                        s.cvprofilevalue(ftype)))
                try:
                    n=st.node(cvt=self.cvt,ps=ps,profile=p,check=c,_member=True)
                except Exception:
                    continue
                if g in (n.get('groups') or []) and g not in (n.get('done') or []):
                    # the index status is rebuilt from, read the way it reads it
                    # (lift.verified_groups_by_ps_profile: params.ftype())
                    idx=[s for s in (dbidx.get(ps,{}).get(p) or [])
                         if self.getitemgroup(s,c)==g]
                    bad=[(getattr(s,'id','?'),s.verificationtextvalue(p,ftype))
                         for s in idx if code not in s.verificationtextvalue(p,ftype)]
                    says=g in (lift_done.get(ps,{}).get(p,{}).get(c) or ())
                    nodes.append((p,c,len(idx),bad[:5],
                                  'LIFT says VERIFIED' if says else 'LIFT says unverified'))
            log.error("DIAG-lost-verification: joining %s→%s unverified %r; words in it "
                      "without the code (profile, check, id, own profile): %s | member "
                      "nodes holding it unverified (profile, check, n in db index, "
                      "code-less there (id, its codes)): %s",
                      x,y,g,missing[:15] or 'none found in the slices',
                      nodes[:8] or 'none')
    def updatebygroupsense(self,x,y,updateforms=False,updatestatus=True):
        """Generator: moves all senses from group x to group y.
        Yields 0-100 progress. Post-work (reloadstatusdata, distinguish
        updates, maybewrite) is handled after generator exhaustion.
        """
        check=self.program.params.check()
        profile=self.program.slices.profile()
        pooled=self.pool_senses_in_group(x) #across the pool, when pooled
        if pooled is None:
            pooled=self.program.slices.inslice(self.getsensesingroup(check,x)) #by annotations, for C/V
        # one per sameSort set: marksortgroup writes to the whole set
        senses=samesort.representatives(self.program,pooled)
        ftype=self.program.params.ftype()
        if not senses:
            log.info("No senses for {check}={value}".format(check=check,value=x))
            return
        kwargs={'not_sorting':True,
                'updateforms':updateforms
                }
        # A word keeps the verification it had: one carrying '<check>=x' gets
        # '<check>=y'; one without stays unverified. Marking them all verified
        # made renaming an unverified group verify it (2026-10-13).
        vftype=self.verification_ftype(check)
        n=len(senses)
        for i, sense in enumerate(senses):
            c,p=self.word_slot(sense,check,profile) #its own, when pooled
            verified=(self.verificationcode(check=c,group=x)
                        in self.segverification(sense,p,vftype))
            self.marksortgroup(sense, y, updateverification=verified,
                                **kwargs)
            yield i * 50 // n  # 0-50 for marksortgroup phase
        if updatestatus:
            _before=self._pooled_done_snapshot(check,profile)
            yield from self.program.settings.reloadstatusdata() # 0-100 mapped to ~50 already
            self._log_lost_verification(_before,check,profile,x,y)
            # The reload clears every group's 'done' and restores it only for
            # segmental checks, so each profile rename un-verified every
            # syllable profile group in every class (Kent 2026-11-12: "why am
            # I verifying CVC words right now?"). Restore it from LIFT here.
            if getattr(self,'cvt',None)=='σ' and hasattr(
                                        self,'rebuild_syllable_profile_done'):
                self.rebuild_syllable_profile_done()
                # The reload also emptied the PREP checks' groups (#C/C#/syls),
                # so prep read incomplete and the board fell back to the
                # primitive stage after a join (Kent 2026-11-13). build()
                # restores their groups and 'done' from LIFT.
                if hasattr(self,'syllable_slices'):
                    self.syllable_slices(rebuild=True)
        for t in list(self.program.status.distinguished()):
            if x in t:
                self.program.status.undistinguish(t)
                self.program.status.distinguish((y if t[0]==x else t[0],y if t[1]==x else t[1]))
        self.maybewrite()
        log.info("updatebygroupsense finished converting {x} to {y}".format(x=x,y=y))
