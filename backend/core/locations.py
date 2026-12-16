# coding=UTF-8
"""Sorting LOCATIONS from CV profiles, both ways, to try on real data (Kent, 2026-11-25).

Draft of the cross-profile segmental sort (agenda: cross_profile_segmental_sort.md).

Profiles are first reduced to plain C and V: every consonant type (N G S D ʔ) is C, Ṽ is V, and marks
(length, tone, '=', '<', '.') are dropped — so CVN counts with CVC here (tone keeps the difference; this is
only for segments). Each segment of the reduced profile then gets ONE location, the check that sorts it:
- a word's first segment: '#C' / '#V'; its last: 'C#' / 'V#'; a one-segment word ('V'): '#V';
- any other segment: its ordinal (Cn = the nth C, as the current checks count) and the word's beginning
  through it, with runs of the OTHER type collapsed to one ('CCV' → 'CV' for a vowel). When that beginning
  simply alternates, it is named by its first segment: V2#C = 2nd vowel of a C-initial word (CVCV_,
  CVCCV_, CCVCV_ …); C1#V = 1st C of a V-initial word (VC_, VVC_). Otherwise the beginning is spelled out:
  'V2 CVV_' (two vowels in a row), 'C3 CVCC_' (2nd C of a cluster).
`report(counts)` gives the log lines: profiles → locations, locations → profiles, and a coverage summary
(locations needed for the top profiles; the other profiles those don't fully cover). Pure: no program, no
frontend; `log_report(profilesbysense, ...)` is the load-time entry point.
"""
import functools
import re
from utilities import logsetup

log = logsetup.getlog(__name__)

CONSONANTS = ('C', 'N', 'G', 'S', 'D', 'ʔ')
VOWELS = ('V', 'Ṽ')
MARKS = ('̃', 'ː', '̀', '=', '<', '.')     # the rest of ProfileAnalyzer.profilelegit


def reduce(profile):
    """The profile as plain C and V; None if it has a character outside the profile alphabet."""
    out = ''
    for ch in profile:
        if ch in CONSONANTS:
            out += 'C'
        elif ch in VOWELS:
            out += 'V'
        elif ch not in MARKS:
            return None
    return out or None


def _alternates(s):
    return all(a != b for a, b in zip(s, s[1:]))


def locations(profile):
    """[(segment index, location)] for each segment of the reduced profile; None if it isn't one."""
    p = reduce(profile)
    if p is None:
        return None
    last = len(p) - 1
    seen = {'C': 0, 'V': 0}
    out = []
    for i, seg in enumerate(p):
        seen[seg] += 1
        if i == 0:
            loc = '#' + seg
        elif i == last:
            # word-final: C#/V#, whatever its ordinal — CV's and CCV's only
            # vowel too, as CVC's C2 is C# (Kent 2026-12-03; it was V1#C,
            # with CVC's and CVCV's V1, from 2026-11-25)
            loc = seg + '#'
        else:
            other = 'V' if seg == 'C' else 'C'
            begin = re.sub(other + '+', other, p[:i + 1])
            if _alternates(begin):
                loc = '{}{}#{}'.format(seg, seen[seg], begin[0])
            else:
                loc = '{}{} {}_'.format(seg, seen[seg], begin)
        out.append((i, loc))
    return out


SINGLE_CHECK = re.compile(r'^([CV])(\d+)$')


def segment_index(profile, check):
    """Where check 'Cn'/'Vn' falls in `profile`: the index of its nth LITERAL C/V (as the current
    checks count them; N, G, … are not C here), which is also its index in the reduced profile. None if
    the check isn't a single-segment check, or the profile hasn't that many."""
    m = SINGLE_CHECK.match(check or '')
    if not m:
        return None
    seg, n = m.group(1), int(m.group(2))
    i = -1
    for ch in profile:
        if ch in CONSONANTS or ch in VOWELS:
            i += 1
            if ch == seg:
                n -= 1
                if not n:
                    return i
        elif ch not in MARKS:
            return None
    return None


EQUAL_CHECK = re.compile(r'^([CV])\d+(?:=\1\d+)+$')
# The suffix '=' locations carried until 2026-12-16 ('V1=V2 apart'). Kent: "I'd rather just have
# C1=C2=p" — the PROFILE decides which pool a word joins, so the name needn't. Kept only to read
# and rename codes written with it (ProfileAnalyzer.move_pool_verifications).
LEGACY_APART = ' apart'


def is_equality_location(location):
    """Is `location` an '=' pool (V1=V2, C1=C2=C3 …)? Its name is the check's own."""
    return bool(EQUAL_CHECK.match(str(location or '')))


def equality_location(profile, check):
    """The pool of an '=' check (V1=V2, C1=C2=C3 …) in `profile` (Kent 2026-12-03): the check's own
    name, when every two consecutive slots have the other type between them (CVCV, VCV, CVCVC:
    harmony, copying — one question in all of them); None when any two TOUCH (CVV: a long vowel;
    CCV: a geminate or cluster — a different question), so those stay unpooled, sorted one profile
    at a time. The same name can be pooled in one profile and not in another (C1=C2 of CVC vs CCV):
    which, the profile says. None also for anything that isn't an '=' check, or a slot the profile
    hasn't."""
    if not EQUAL_CHECK.match(check or ''):
        return None
    idx = [segment_index(profile, part) for part in check.split('=')]
    if None in idx:
        return None
    if any(b - a < 2 for a, b in zip(idx, idx[1:])):
        return None
    return check


def check_location(profile, check):
    """The location a profile's check sorts (C2 of CVC → 'C#'; V1=V2 of CVCV → 'V1=V2');
    None if it has none. A class ('C1C': words with no profile yet) sorts its locations by name."""
    if CLASS.match(profile or ''):
        return check if check in class_locations(profile) else None
    if EQUAL_CHECK.match(check or ''):
        return equality_location(profile, check)
    i = segment_index(profile, check)
    if i is None:
        return None
    return dict(locations(profile) or ()).get(i)


def checks_of(profile):
    """{check: location} for every check of the profile that has a location: each single segment, and
    each '=' check over consecutive ordinals (V1=V2, V2=V3, V1=V2=V3 …) whose slots are apart. Chains
    the program doesn't offer (V2=V3=V4) can appear here; they are never a page's check, so no pool
    is ever named after them."""
    out, seen = {}, {'C': 0, 'V': 0}
    for ch in profile:
        if ch in ('C', 'V'):
            seen[ch] += 1
            check = '{}{}'.format(ch, seen[ch])
            loc = check_location(profile, check)
            if loc:
                out[check] = loc
    for seg, n in seen.items():
        for i in range(1, n):
            for j in range(i + 1, n + 1):
                check = '='.join('{}{}'.format(seg, k) for k in range(i, j + 1))
                loc = equality_location(profile, check)
                if loc:
                    out[check] = loc
    return out


# POOL VERIFICATION (Kent 2026-12-03/04). Every segmental check that sorts a LOCATION is verified in
# ONE field per word that no profile names, '<ftype> pool verification', as location codes ('#C=p',
# 'C#=t', 'V#=a', 'V2#C=e', 'V1=V2=a'). A code stands while the word still has that location:
# its profile (or, with none, its #_/_# primitives for the EDGES) — so a profile change keeps what
# stays in place (CVC → CVCVC keeps #C, V1#C and C#), and C_1_C → C_1_V is a real change for C#
# alone. A profile's own field keeps only what has no location: unpooled checks (touching '='
# slots, CVV's V1=V2) and tone codes. Sense.verificationtextvalue merges the two, so callers
# still read and write check codes ('C2=t' on CVC).
EDGES = ('#C', '#V', 'C#', 'V#', 'C1#V', 'V1#C')

# A WORD WITH NO PROFILE YET joins the edge pools by its PROFILE CLASS, the name the σ sort
# already uses: '<#_><syls><_#>' ('C1C'; params.compose_profile_class). Its checks ARE locations:
# the edges its class settles (Kent 2026-12-03/04). Only the pool code reads a class that way;
# the σ sort's own '<class> <ftype> verification' field is never touched.
CLASS = re.compile(r'^([CV])(\d+)([CV])$')


def class_name(initial, syls, final):
    """'C1C' for primitives #_=C, syls=1, _#=C; None unless all three are known."""
    if initial in ('C', 'V') and final in ('C', 'V') and str(syls or '').isdigit():
        return '{}{}{}'.format(initial, int(syls), final)
    return None


def class_locations(cls):
    """The edge locations a class settles, in order: its start (#C/#V), its first segment of the
    other type where that is certainly not its last (V1#C, C1#V), and its end (C#/V#) where that
    is certainly not its start. ('V1V' may be V or VV; 'V1C' may be VC or VCC: left out.)"""
    m = CLASS.match(cls or '')
    if not m:
        return ()
    b, n, e = m.group(1), int(m.group(2)), m.group(3)
    out = ['#' + b]
    if b == 'C' and not (n == 1 and e == 'V'):
        out.append('V1#C')
    if b == 'V' and n >= 2:
        out.append('C1#V')
    if not (n == 1 and b == 'V' and e == 'V'):
        out.append(e + '#')
    return tuple(out)


@functools.lru_cache(maxsize=4096)
def _pool_checks(profile):
    if CLASS.match(profile):
        return tuple((loc, loc) for loc in class_locations(profile))
    return tuple(checks_of(profile).items())


def pool_checks(profile):
    """{check: location} for every check of `profile` that sorts a location (a class's checks are
    its locations). Cached: every verification read of a word asks."""
    return dict(_pool_checks(profile or ''))


def edge_checks(profile):
    """{check: location} for the profile's checks at a word EDGE (EDGES)."""
    return {c: l for c, l in pool_checks(profile).items() if l in EDGES}


def edge_ok(location, initial=None, final=None):
    """Could a word whose primitives are #_=`initial`, _#=`final` ('C'/'V'; anything else is
    unknown, so it doesn't count against) have this location? Only the EDGES can be judged from
    the primitives; any other location: yes (its profile decides)."""
    def agrees(value, want):
        return value not in ('C', 'V') or value == want
    if location in ('#C', 'V1#C'):
        return agrees(initial, 'C')
    if location in ('#V', 'C1#V'):
        return agrees(initial, 'V')
    if location == 'C#':
        return agrees(final, 'C')
    if location == 'V#':
        return agrees(final, 'V')
    return True


def _is_location_code_name(name, located):
    """A name in a profile field that is a LOCATION, not a check: written there before the pool
    field, beside its check code (pooled 'C#=t', 'V2#C=e', 'C2 CC_=d')."""
    return (name in located or '#' in name or name.endswith(LEGACY_APART)
            or name.endswith('_'))


def split_codes(profile, codes):
    """A profile's verification list → (codes for the profile field, {location: group}).
    Located checks' codes become location codes; location codes already in the list (written
    beside their check code before the pool field) are dropped in favour of the check code."""
    checks = pool_checks(profile)
    located = set(checks.values())
    keep, pool = [], {}
    for code in codes:
        name, sep, group = code.rpartition('=')
        if sep and name in checks:
            pool[checks[name]] = group
        elif sep and _is_location_code_name(name, located):
            continue
        else:
            keep.append(code)
    return keep, pool


def merge_codes(profile, profile_codes, pool, ok=None):
    """The verification list a profile's readers see: its own field's codes, with each located
    check's code from `pool` ({location: group}) under the check's name. A located check's code
    still in the profile field (written before the pool field) stands only where `pool` has
    nothing for that location. `ok(location)`: False drops a location (the word's primitives no
    longer give it); `pool` is expected to be filtered the same way already."""
    checks = pool_checks(profile)
    located = set(checks.values())
    legacy, out = {}, []
    for code in profile_codes:
        name, sep, group = code.rpartition('=')
        if sep and name in checks:
            legacy[name] = group
        elif sep and _is_location_code_name(name, located):
            continue
        else:
            out.append(code)
    for check, loc in checks.items():
        if ok is not None and not ok(loc):
            continue
        group = pool.get(loc, legacy.get(check))
        if group:
            out.append('{}={}'.format(check, group))
    return out


def locations_of_word(profile, initial=None, final=None, syls=None):
    """The locations a word has now: its profile's (checked against its primitives at the edges),
    or with no profile, its class's. None when that can't be told (no profile, primitives not
    all known): then nothing should be dropped for it."""
    if profile and (reduce(profile) is not None or CLASS.match(profile)):
        return {l for l in pool_checks(profile).values() if edge_ok(l, initial, final)}
    cls = class_name(initial, syls, final)
    return set(class_locations(cls)) if cls else None


def members(location, profiles):
    """[(profile, check)] that a pooled `location` reads and writes, over `profiles` (a class
    row's check is the location itself)."""
    return [(p, c) for p in profiles for c, loc in pool_checks(p).items() if loc == location]


def parse_code(code):
    """'C2=x' → ('C2', 'x'); None for anything but a single-segment check's code (V1=V2=x, …)."""
    check, sep, group = (code or '').rpartition('=')
    if sep and group and SINGLE_CHECK.match(check):
        return check, group
    return None


def sync_location_codes(profile, codes, pooled=()):
    """`codes` (a profile's verification list) with its LOCATION codes kept true. A location code sits
    beside a check's code ('C2=t' + 'C#=t' in CVC's list) when that check was verified POOLED — with the
    whole location, across profiles — so the field shows what was verified in what context (Kent,
    2026-11-25). Verifying one profile alone writes the check code only.
    - pooled: the checks just verified pooled; each gets its location code (for its current group).
    - Any location code whose check code is gone or now names another group is dropped, so unsorting
      or re-sorting a check (in either mode) takes its pooled verification with it.
    Location names are never check names ('#C', 'V1#C', 'C2 CC_'), so readers that look for an exact
    '<check>=' part are unaffected. Verification only: annotations stay keyed by check name."""
    locs = checks_of(profile)
    if not locs:
        return list(codes)
    groups = dict(filter(None, map(parse_code, codes)))        # check → group
    by_loc = {loc: check for check, loc in locs.items()}
    out = []
    for code in codes:
        name, _sep, group = code.rpartition('=')
        if by_loc.get(name) == name:
            out.append(code)   # an '=' check: its location has its own name (2026-12-16)
            continue
        if name in by_loc and groups.get(by_loc[name]) != group:
            continue                                           # its check moved on
        if '#' in name and name not in by_loc:
            continue   # a location this profile no longer has (CV's V1#C → V#, 2026-12-03)
        out.append(code)
    for check in pooled:
        if check in locs and check in groups:
            loc_code = '{}={}'.format(locs[check], groups[check])
            if loc_code not in out:
                out.append(loc_code)
    return out


def carry(current, fields, annotations):
    """What to change when a word's profile is now `current`, so a check whose LOCATION didn't change
    keeps its verification (Kent, 2026-11-25: C1 of CV → CVC keeps C1; → VCV, rechecked from scratch).

    fields: {profile: [verification codes]} — the word's segmental verification fields; annotations:
    {check: group} — its group annotations. A code under an older profile counts only while the
    annotation still holds it (it is the word's current group). Returns (codes to add under `current`,
    {check: group} annotations to set, [checks] whose annotations to clear — groups sorted at a location
    the check no longer has). Codes under the old profiles stay: they are true for that profile."""
    verified = {}
    for code in fields.get(current, ()):
        parsed = parse_code(code)
        if parsed:
            verified[parsed[0]] = parsed[1]
    evidence = {}   # location → {group}, from older profiles' codes the annotations still hold
    stale = set()   # checks whose annotated group was sorted at another location
    pooled = set()  # (location, group) verified pooled under an older profile: stays pooled
    mine = checks_of(current)
    for profile, codes in fields.items():
        if profile == current:
            continue
        pooled.update(tuple(c.rpartition('=')[::2]) for c in codes
                      if c.rpartition('=')[0] in checks_of(profile).values())
        for code in codes:
            parsed = parse_code(code)
            if not parsed or annotations.get(parsed[0]) != parsed[1]:
                continue
            loc = check_location(profile, parsed[0])
            if loc in EDGES:
                continue  # named by place, verified in the pool field: nothing to carry
            if loc:
                evidence.setdefault(loc, set()).add(parsed[1])
            if loc != mine.get(parsed[0]):
                stale.add(parsed[0])
    add, set_ann = [], {}
    for check, loc in mine.items():
        if loc in EDGES:
            continue
        groups = evidence.get(loc, set())
        if check in verified or len(groups) != 1:
            continue
        group = next(iter(groups))
        add.append('{}={}'.format(check, group))
        if (loc, group) in pooled:
            add.append('{}={}'.format(loc, group))
        set_ann[check] = group
    clear = sorted(c for c in stale if c not in verified and c not in set_ann)
    return add, set_ann, clear


def reduce_counts(counts):
    """counts {profile: items} → ({reduced profile: items}, {reduced: [profiles merged into it]},
    [profiles that aren't profiles])."""
    reduced, merged, bad = {}, {}, []
    for profile, n in counts.items():
        r = reduce(profile)
        if r is None:
            bad.append(profile)
            continue
        reduced[r] = reduced.get(r, 0) + n
        merged.setdefault(r, []).append(profile)
    return reduced, merged, bad


def correspondence(counts):
    """counts {profile: items} → (by_profile {reduced profile: [locations]}, by_location {location:
    {reduced profile: items}}, bad [profiles that aren't profiles])."""
    reduced, _merged, bad = reduce_counts(counts)
    by_profile, by_location = {}, {}
    for profile, n in reduced.items():
        by_profile[profile] = [loc for _i, loc in locations(profile)]
        for loc in by_profile[profile]:
            by_location.setdefault(loc, {})[profile] = n
    return by_profile, by_location, bad


def _by_items(counts, profiles):
    return sorted(profiles, key=lambda p: (-counts[p], len(p), p))


def coverage(counts, top=5):
    """(top reduced profiles, the locations they need, [(profile, missing locations)] for every other
    profile those locations don't fully cover), most items first."""
    reduced, _merged, _bad = reduce_counts(counts)
    by_profile, _by_loc, _bad = correspondence(counts)
    tops = _by_items(reduced, by_profile)[:top]
    needed = []
    for p in tops:
        needed += [loc for loc in by_profile[p] if loc not in needed]
    uncovered = [(p, [loc for loc in by_profile[p] if loc not in needed])
                 for p in _by_items(reduced, by_profile) if p not in tops]
    return tops, needed, [(p, miss) for p, miss in uncovered if miss]


def report(counts, top=5):
    """The log text, as a list of lines."""
    reduced, merged, bad = reduce_counts(counts)
    by_profile, by_location, _bad = correspondence(counts)
    total = sum(reduced.values())
    lines = ["LOCATIONS: {} profiles ({} as plain C/V), {} items".format(
                len(counts) - len(bad), len(reduced), total),
             "Profiles → locations (items):"]
    for p in _by_items(reduced, by_profile):
        lines.append("  {} ({}): {}".format(p, reduced[p], ', '.join(by_profile[p])))
    lines.append("Locations → profiles (items):")
    for loc in sorted(by_location, key=lambda l: (-sum(by_location[l].values()), l)):
        profs = by_location[loc]
        lines.append("  {} [{}]: {}".format(loc, sum(profs.values()), ' '.join(
            '{}({})'.format(p, profs[p]) for p in _by_items(profs, profs))))
    folded = {r: ps for r, ps in merged.items() if ps != [r]}
    if folded:
        lines.append("Reduced to plain C/V:")
        for r in _by_items(reduced, folded):
            lines.append("  {} ← {}".format(r, ' '.join(
                '{}({})'.format(p, counts[p]) for p in _by_items(counts, folded[r]))))
    if bad:
        lines.append("Not profiles (left out): " + ' '.join(
            '{}({})'.format(p, counts[p]) for p in sorted(bad)))
    tops, needed, uncovered = coverage(counts, top)
    lines.append("SUMMARY: the top {} profiles: {}".format(len(tops), ' '.join(
        '{}({})'.format(p, reduced[p]) for p in tops)))
    lines.append("  need {} locations: {}".format(len(needed), ', '.join(needed)))
    covered = total - sum(reduced[p] for p, _m in uncovered)
    lines.append("  these cover {} of {} items completely".format(covered, total))
    lines.append("  profiles NOT completely covered ({}, {} items):".format(
        len(uncovered), total - covered))
    for p, miss in uncovered:
        lines.append("    {} ({}): also needs {}".format(p, reduced[p], ', '.join(miss)))
    return lines


def counts_from(profilesbysense, skip=()):
    """{profile: items}, pooled over ps (segments aren't sliced by ps by default). profilesbysense is
    {ps: {profile: [senses]}} (+ 'analang'/'ftype'); `skip` = {ps: names} not to count (ad hoc groups)."""
    counts = {}
    for ps, profiles in profilesbysense.items():
        if not isinstance(profiles, dict):
            continue
        for profile, senses in profiles.items():
            if profile in skip.get(ps, ()):
                continue
            try:
                n = len(set(senses))
            except TypeError:
                n = len(senses)
            counts[profile] = counts.get(profile, 0) + n
    return counts


def log_report(profilesbysense, adhoc=None, top=10):
    """Write the report to the log. Never raises: this is diagnostics."""
    try:
        counts = counts_from(profilesbysense, adhoc or {})
        if counts:
            log.info('\n'.join(report(counts, top)))
    except Exception as e:
        log.info("locations report failed: %s", e)
