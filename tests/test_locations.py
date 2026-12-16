"""Sorting locations from CV profiles (backend/core/locations.py; Kent, 2026-11-25)."""
from backend.core import locations as L


def locs(profile):
    return [loc for _i, loc in L.locations(profile)]


def test_edges_only():
    assert locs('VC') == ['#V', 'C#']


def test_a_words_only_vowel_is_word_final_when_it_ends_the_word():
    # Kent 2026-12-03: CV's and CCV's V1 is V#, as CVC's C2 is C# (was V1#C from 2026-11-25)
    assert locs('CV') == ['#C', 'V#']
    assert locs('CCV') == ['#C', 'C2 CC_', 'V#']
    assert locs('VCV') == ['#V', 'C1#V', 'V#']


def test_one_vowel_word_is_word_initial():
    assert locs('V') == ['#V']


def test_alternating_beginnings_are_named_by_the_first_segment():
    assert locs('VCVC') == ['#V', 'C1#V', 'V2#V', 'C#']
    assert locs('CVCV') == ['#C', 'V1#C', 'C2#C', 'V#']


def test_runs_of_the_other_type_collapse():
    # Kent: V1#C = V1 CV_, CCV_, CCCV_; C1#V = C1 VC_, VVC_; V2#C = CVCV_, CVCCV_, CCVCV_; V2#V = VCV_, VCCV_
    assert locs('CVC')[1] == locs('CCVC')[2] == locs('CCCVC')[3] == 'V1#C'
    assert locs('VVCV')[2] == 'C1#V'
    assert locs('CVCVC')[3] == locs('CVCCVC')[4] == locs('CCVCVC')[4] == 'V2#C'
    assert locs('VCVC')[2] == locs('VCCVC')[3] == 'V2#V'


def test_runs_of_the_same_type_are_spelled_out():
    assert locs('CVVC') == ['#C', 'V1#C', 'V2 CVV_', 'C#']
    assert locs('CVCCV') == ['#C', 'V1#C', 'C2#C', 'C3 CVCC_', 'V#']


def test_consonant_types_and_marks_reduce_to_plain_c_and_v():
    assert L.reduce('NVGVʔ') == 'CVCVC'
    assert L.reduce('CVːCV̀') == 'CVCV'
    assert locs('CVN') == locs('CVC') == ['#C', 'V1#C', 'C#']


def test_not_a_profile():
    assert L.locations('Invalid') is None
    assert L.locations('') is None


def test_correspondence_both_ways_on_reduced_profiles():
    by_p, by_l, bad = L.correspondence({'CV': 10, 'CVCV': 3, 'CVːCV': 1, 'xx': 1})
    assert by_p['CVCV'] == ['#C', 'V1#C', 'C2#C', 'V#']
    assert by_l['#C'] == {'CV': 10, 'CVCV': 4}
    assert by_l['C2#C'] == {'CVCV': 4}
    assert bad == ['xx']


def test_coverage_lists_what_the_top_profiles_leave_out():
    counts = {'CV': 10, 'CVCV': 8, 'CVC': 1, 'VCV': 1}
    tops, needed, uncovered = L.coverage(counts, top=2)
    assert tops == ['CV', 'CVCV']
    assert needed == ['#C', 'V#', 'V1#C', 'C2#C']   # CV's final vowel is V# (2026-12-03)
    assert uncovered == [('CVC', ['C#']), ('VCV', ['#V', 'C1#V'])]   # ties: shorter, then A–Z


def test_counts_pool_ps_and_skip_ad_hoc_groups():
    pbs = {'analang': 'en', 'Noun': {'CV': ['a', 'b'], 'mine': ['c']}, 'Verb': {'CV': ['d']}}
    assert L.counts_from(pbs, {'Noun': {'mine': []}}) == {'CV': 3}


def test_a_check_maps_to_its_location_and_back():
    assert L.check_location('CVC', 'C2') == 'C#'
    assert L.check_location('CVCVC', 'C3') == 'C#'
    assert L.check_location('CVCVC', 'C2') == 'C2#C'
    assert L.check_location('NCV', 'C1') == 'C2 CC_'   # C1 = the literal C; N is a C here
    assert L.check_location('CV', 'C2') is None
    assert L.checks_of('CVC') == {'C1': '#C', 'V1': 'V1#C', 'C2': 'C#', 'C1=C2': 'C1=C2'}
    assert L.members('C#', ['CV', 'CVC', 'CVCVC']) == [('CVC', 'C2'), ('CVCVC', 'C3')]


def test_equality_checks_pool_only_where_their_slots_are_apart():
    # Kent 2026-12-03: separated slots pool; touching slots (long V, geminate/cluster) stay unpooled
    # Kent 2026-12-16: the pool is named by the check itself; the PROFILE says whether it pools
    assert L.check_location('CVCV', 'V1=V2') == 'V1=V2'
    assert L.check_location('VCV', 'V1=V2') == 'V1=V2'
    assert L.check_location('CVCVC', 'V1=V2') == 'V1=V2'
    assert L.check_location('CVV', 'V1=V2') is None
    assert L.check_location('CVVC', 'V1=V2') is None
    assert L.check_location('CVC', 'C1=C2') == 'C1=C2'
    assert L.check_location('CCV', 'C1=C2') is None
    assert L.check_location('CVCVCV', 'V1=V2=V3') == 'V1=V2=V3'
    assert L.check_location('CVVCV', 'V1=V2=V3') is None          # one touching pair: unpooled
    assert L.check_location('CV', 'V1=V2') is None                # no second slot
    assert L.members('V1=V2', ['CV', 'CVV', 'CVCV', 'VCV', 'CVCVC']) == [
        ('CVCV', 'V1=V2'), ('VCV', 'V1=V2'), ('CVCVC', 'V1=V2')]
    assert 'V1=V2' not in L.checks_of('CVV')
    assert L.is_equality_location('V1=V2') and not L.is_equality_location('V#')


def test_equality_codes_by_field_not_by_name():
    # Caa (CVV) keeps V1=V2 in its profile field; CaCa (CVCV) in the pool field
    assert L.split_codes('CVV', ['V1=V2=a']) == (['V1=V2=a'], {})
    assert L.split_codes('CVCV', ['V1=V2=a']) == ([], {'V1=V2': 'a'})
    assert L.merge_codes('CVCV', [], {'V1=V2': 'a'}) == ['V1=V2=a']
    assert L.merge_codes('CVV', ['V1=V2=a'], {'V1=V2': 'b'}) == ['V1=V2=a']   # not CVV's pool
    # a word re-profiled CVCV → CVV loses the pooled code; it has no such pool
    assert 'V1=V2' not in L.locations_of_word('CVV', 'C', 'V')
    # legacy profile-field location codes are still recognised (and dropped)
    assert L.split_codes('CVCV', ['V1=V2=a', 'V1=V2 apart=a']) == ([], {'V1=V2': 'a'})


def test_sync_keeps_equality_check_codes():
    # its location has its own name: the check's code is not a stale location code
    assert 'C1=C2=p' in L.sync_location_codes('CVC', ['C1=p', 'C2=p', 'C1=C2=p'])


def test_parse_code_takes_single_segment_checks_only():
    assert L.parse_code('C2=x') == ('C2', 'x')
    assert L.parse_code('V1=V2=1') is None


def test_carry_leaves_edges_alone():
    # Kent 2026-12-04: edge groups are named by place and verified in the pool field, so a
    # profile change needs nothing carried for them (CVC → CVCVC; CV → VCV)
    fields = {'CVC': ['C1=p', 'V1=a', 'C2=t']}
    assert L.carry('CVCVC', fields, {'C1': 'p', 'V1': 'a', 'C2': 't'}) == ([], {}, [])
    assert L.carry('VCV', {'CV': ['C1=p', 'V1=a']}, {'C1': 'p', 'V1': 'a'}) == ([], {}, [])


def test_carry_keeps_an_inner_check_that_did_not_move():
    # CCVC → CCVCV: C2 is 'C2 CC_' in both (inside the word); C1 is an edge: not carried
    add, set_ann, clear = L.carry('CCVCV', {'CCVC': ['C1=p', 'C2=r']}, {'C1': 'p', 'C2': 'r'})
    assert add == ['C2=r'] and set_ann == {'C2': 'r'} and clear == []


def test_carry_drops_an_inner_check_that_moved():
    # CVCCV → CVCVCV: C3 was 'C3 CVCC_' (after a cluster), now C3#C: sorted again
    add, set_ann, clear = L.carry('CVCVCV', {'CVCCV': ['C3=d']}, {'C3': 'd'})
    assert add == [] and set_ann == {} and clear == ['C3']


def test_carry_ignores_codes_the_annotation_no_longer_holds_and_existing_ones():
    fields = {'CVC': ['C1=p'], 'CV': ['C1=b']}
    assert L.carry('CV', fields, {'C1': 'b'}) == ([], {}, [])          # already verified under CV
    assert L.carry('CVCV', {'CVC': ['C1=p']}, {'C1': 'b'}) == ([], {}, [])   # resorted since


def test_location_codes_only_for_checks_verified_pooled():
    codes = ['C1=p', 'V1=a', 'C2=t']
    assert L.sync_location_codes('CVC', codes) == codes                # one profile: check codes only
    assert L.sync_location_codes('CVC', codes, ('C2',)) == codes + ['C#=t']
    assert L.sync_location_codes('CVCV', ['V1=V2=a', 'C2=t'], ('C2',)) == \
        ['V1=V2=a', 'C2=t', 'C2#C=t']


def test_location_codes_follow_their_check_codes():
    # C2 unsorted: its C# code goes; C2 re-sorted one profile alone: the old pooled C# code goes
    assert L.sync_location_codes('CVC', ['C1=p', '#C=p', 'C#=t']) == ['C1=p', '#C=p']
    assert L.sync_location_codes('CVC', ['C2=d', 'C#=t']) == ['C2=d']
    assert L.sync_location_codes('CVC', ['C2=d', 'C#=t'], ('C2',)) == ['C2=d', 'C#=d']
    assert L.sync_location_codes('CVC', []) == []
    # CV's V1 moved from V1#C to V# (2026-12-03): the old location's code goes
    assert L.sync_location_codes('CV', ['C1=p', 'V1=a', 'V1#C=a']) == ['C1=p', 'V1=a']


def test_carry_keeps_pooled_verification_pooled():
    # CVCV → CVCVC: C2 is C2#C (inside) in both
    single = {'CVCV': ['C2=t']}
    pooled = {'CVCV': ['C2=t', 'C2#C=t']}
    assert L.carry('CVCVC', single, {'C2': 't'})[0] == ['C2=t']
    assert L.carry('CVCVC', pooled, {'C2': 't'})[0] == ['C2=t', 'C2#C=t']


def test_report_shows_merges_and_ends_with_the_summary():
    text = '\n'.join(L.report({'CV': 10, 'CVN': 2, 'VCV': 1}, top=1))
    assert 'CVC ← CVN(2)' in text
    assert 'SUMMARY' in text and 'VCV (1): also needs #V, C1#V' in text   # V# comes with CV
