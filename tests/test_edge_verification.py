"""EDGE VERIFICATION in one location-coded field (Kent 2026-12-03).

A word's edge segments (#C, #V, C#, V#, C1#V, V1#C) are verified in its ONE
'<ftype> edge verification' field as location codes ('#C=k', 'C#=n'); a profile's
own field keeps only what needs the profile. Sense.verificationtextvalue merges
the two, so callers still read and write check codes ('C2=n' on CVC). A code
stands while the word's #C/C# primitives still give it that location.
"""
from types import SimpleNamespace

from backend.core import locations as L
from tonefixture import ANALANG, load_lift, reload_lift, sense


# --- the pure rules (locations.py) ------------------------------------------

def test_edge_checks_are_the_checks_at_word_edges():
    assert L.edge_checks('CVC') == {'C1': '#C', 'V1': 'V1#C', 'C2': 'C#'}
    assert L.edge_checks('CV') == {'C1': '#C', 'V1': 'V#'}
    assert L.edge_checks('VCV') == {'V1': '#V', 'C1': 'C1#V', 'V2': 'V#'}
    assert L.edge_checks('CVCVC') == {'C1': '#C', 'V1': 'V1#C', 'C3': 'C#'}   # C2, V2: inside
    assert L.edge_checks('') == {} and L.edge_checks('Invalid') == {}


def test_an_edge_stands_while_the_primitives_give_it():
    assert L.edge_ok('#C', 'C', 'V') and not L.edge_ok('#C', 'V', 'V')
    assert L.edge_ok('C#', 'C', 'C') and not L.edge_ok('C#', 'C', 'V')
    assert L.edge_ok('V#', None, 'V') and not L.edge_ok('V#', None, 'C')
    assert L.edge_ok('V1#C', 'C', None) and not L.edge_ok('V1#C', 'V', None)
    assert L.edge_ok('C1#V', 'V', None) and not L.edge_ok('C1#V', 'C', None)
    assert L.edge_ok('#C', None, None) and L.edge_ok('#C', '?', '')   # unknown: no say
    assert not L.edge_ok('V2#C', 'C', 'C')                             # not an edge


def test_split_sends_edge_checks_to_location_codes():
    keep, edge = L.split_codes('CVC', ['C1=k', 'V1=a', 'C2=n', 'C1=C2=NA', 'C#=n'])
    assert keep == ['C1=C2=NA']                      # the old pooled 'C#=n' goes too
    assert edge == {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    keep, edge = L.split_codes('CVCVC', ['C2=m', 'V2=i', 'Isolation=1'])
    assert keep == ['C2=m', 'V2=i', 'Isolation=1'] and edge == {}


def test_merge_reads_edges_under_the_profiles_check_names():
    edge = {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    assert L.merge_codes('CVC', ['C1=C2=NA'], edge) == ['C1=C2=NA', 'C1=k', 'V1=a', 'C2=n']
    # the same edge field under CVCVC: C# is C3 there; C2/V2 are the profile's own
    assert L.merge_codes('CVCVC', ['C2=m'], edge) == ['C2=m', 'C1=k', 'V1=a', 'C3=n']
    # an edge check code still in the profile field stands only where the edge field is silent
    assert L.merge_codes('CVC', ['C1=x', 'C2=y'], {'C#': 'n'}) == ['C1=x', 'C2=n']
    # ok() drops a location the primitives no longer give (legacy code too)
    assert L.merge_codes('CVC', ['C2=y'], {'#C': 'k'}, ok=lambda l: l != 'C#') == ['C1=k']


# --- on a real LIFT sense (io_put.lift.Sense) --------------------------------

def _prims(s, initial, final):
    s.annotationvaluebyftypelang('lc', ANALANG, '#C', initial)
    s.annotationvaluebyftypelang('lc', ANALANG, 'C#', final)


def test_a_write_splits_and_a_read_merges(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')                                    # kan, CVC
    _prims(eye, 'C', 'C')
    eye.verificationtextvalue('CVC', 'lc', value=['C1=k', 'V1=a', 'C2=n', 'C1=C2=NA'])
    assert eye.verificationtextvalue('CVC', 'lc', raw=True) == ['C1=C2=NA']
    assert eye.edgeverification('lc') == {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    assert sorted(eye.verificationtextvalue('CVC', 'lc')) == sorted(
        ['C1=C2=NA', 'C1=k', 'V1=a', 'C2=n'])
    assert eye.cvverificationforcheck('lc', 'C2') == 'n'
    db.write()
    again = sense(reload_lift(db), 'eye')
    assert again.edgeverification('lc') == {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    assert again.verificationtextvalue('CVC', 'lc', raw=True) == ['C1=C2=NA']


def test_removing_a_code_removes_its_location(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    eye.verificationtextvalue('CVC', 'lc', value=['C1=k', 'C2=n'])
    eye.rmverificationvalue('CVC', 'lc', 'C2=n')
    assert eye.edgeverification('lc') == {'#C': 'k'}
    eye.verificationtextvalue('CVC', 'lc', value=[])
    assert eye.edgeverification('lc') == {}
    assert 'lc edge verification' not in eye.fields


def test_edges_survive_a_profile_change_and_go_with_their_primitive(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    eye.verificationtextvalue('CVC', 'lc', value=['C1=k', 'V1=a', 'C2=n'])
    eye.clear_profile_verification('CVC', 'lc')               # what a profile change does
    assert sorted(eye.verificationtextvalue('CVCVC', 'lc')) == ['C1=k', 'C3=n', 'V1=a']
    _prims(eye, 'C', 'V')                                     # C_1_C → C_1_V: a real change for C#
    assert 'C#' not in eye.edgeverification('lc')
    assert eye.edgeverification('lc') == {'#C': 'k', 'V1#C': 'a'}
    assert eye.prune_edge_verification('lc') == ['C#=n']
    assert eye.edgeverification('lc', valid_only=False) == {'#C': 'k', 'V1#C': 'a'}


def test_codes_that_need_the_profile_stay_in_its_field(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    house = sense(db, 'house')                                # tama, CVCV: 'Isolation=1' already
    _prims(house, 'C', 'V')
    house.verificationtextvalue('CVCV', 'lc', value=house.verificationtextvalue(
                                'CVCV', 'lc') + ['C2=m', 'V2=a', 'C1=t'])
    assert house.verificationtextvalue('CVCV', 'lc', raw=True) == ['Isolation=1', 'C2=m']
    assert house.edgeverification('lc') == {'V#': 'a', '#C': 't'}


def test_the_primitive_and_alphabet_fields_are_untouched(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    eye.primitiveverification('lc', value=['#C=C', 'C#=C'])
    assert eye.primitiveverification('lc') == ['#C=C', 'C#=C']
    assert eye.edgeverification('lc') == {}


def test_load_moves_old_edge_codes_out_of_profile_fields(tmp_path, monkeypatch):
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    # as written before the edge field: check codes + a pooled location code, all in CVC's field
    eye.verificationtextvalue('CVC', 'lc', raw=True, value=['C1=k', 'C2=n', 'C#=n', 'C1=C2=NA'])
    go = sense(db, 'go')                                     # dop, CVC: C# says V now
    _prims(go, 'C', 'V')
    go.edgeverification('lc', value={'#C': 'd', 'C#': 'p'})
    writes = []
    fake = SimpleNamespace(program=SimpleNamespace(
        db=db, params=SimpleNamespace(ftype=lambda: 'lc'),
        maybewrite=lambda definitely=False: writes.append(definitely)))
    moved, dropped = ProfileAnalyzer.move_edge_verifications(fake, 'lc')
    assert (moved, dropped) == (1, 1) and writes
    assert eye.verificationtextvalue('CVC', 'lc', raw=True) == ['C1=C2=NA']
    assert eye.edgeverification('lc') == {'#C': 'k', 'C#': 'n'}
    assert go.edgeverification('lc', valid_only=False) == {'#C': 'd'}
    assert ProfileAnalyzer.move_edge_verifications(fake, 'lc') == (0, 0)   # once


def test_the_load_carry_keeps_edges_a_profile_field_never_held(tmp_path, monkeypatch):
    """A word whose CURRENT profile has no field of its own (all its codes are edges) and an
    old profile's field: the carry rewrites the current list — it must not drop the edges."""
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')                                    # CVC
    _prims(eye, 'C', 'C')
    eye.edgeverification('lc', value={'#C': 'k', 'V1#C': 'a', 'C#': 'n'})
    for check, group in (('C1', 'k'), ('V1', 'a'), ('C2', 'n')):
        eye.annotationvaluebyftypelang('lc', ANALANG, check, group)
    eye.verificationtextvalue('CVCC', 'lc', raw=True, value=['C1=k', 'C2=x'])  # left behind
    fake = SimpleNamespace(
        program=SimpleNamespace(db=db, params=SimpleNamespace(ftype=lambda: 'lc'),
                                maybewrite=lambda definitely=False: None),
        profilelegit=['̃', 'N', 'G', 'S', 'D', 'C', 'Ṽ', 'V', 'ʔ', 'ː', '̀', '=', '<', '.'])
    ProfileAnalyzer.carry_location_verifications(fake, 'lc')
    assert eye.edgeverification('lc') == {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    assert 'CVCC lc verification' not in eye.fields           # the old profile's field emptied


def test_status_reads_edges_from_the_edge_field(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    for gloss in ('eye', 'stone'):                            # kan, tob: CVC Nouns
        s = sense(db, gloss)
        _prims(s, 'C', 'C')
        s.annotationvaluebyftypelang('lc', ANALANG, 'C2', 'n')
        s.verificationtextvalue('CVC', 'lc', value=['C2=n'])
    assert sense(db, 'eye').verificationtextvalue('CVC', 'lc', raw=True) == []
    db.load_ps_profiles('lc')
    assert 'n' in db.verified_groups_by_ps_profile('lc')['Noun']['CVC']['C2']
