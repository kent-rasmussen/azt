"""POOL VERIFICATION and PLACE-NAMED EDGE GROUPS (Kent 2026-12-03/04).

- Every check that sorts a pooled location is verified in each word's ONE
  '<ftype> pool verification' field as location codes ('#C=k', 'C#=n',
  'V2#C=e'); a profile's own field keeps only what has no location (unpooled
  '=' checks, tone codes). Sense.verificationtextvalue merges the two, so
  callers still read and write check codes ('C2=n' on CVC).
- A code stands while the word still has that location: its profile, or with
  none its primitives (#_, syls, _#) for the edges.
- Edge GROUPS are annotated by place ('C#', not 'C2'); the Sense maps check
  names to places for its profile, so callers still ask for 'C2'.
- A word with no profile joins the edge pools by its profile class ('C1C'),
  through Sense.classverification — never the σ '<class> lc verification' field.
"""
from types import SimpleNamespace

from backend.core import locations as L
from tonefixture import ANALANG, load_lift, reload_lift, sense


# --- the pure rules (locations.py) ------------------------------------------

def test_pool_checks_are_every_located_check():
    assert L.pool_checks('CVC') == {'C1': '#C', 'V1': 'V1#C', 'C2': 'C#',
                                    'C1=C2': 'C1=C2 apart'}
    assert L.pool_checks('CVCVC')['C2'] == 'C2#C'                       # inside: pooled too
    assert 'V1=V2' not in L.pool_checks('CVV')                          # touching: unpooled
    assert L.edge_checks('CVCVC') == {'C1': '#C', 'V1': 'V1#C', 'C3': 'C#'}
    assert L.pool_checks('') == {} and L.pool_checks('Invalid') == {}


def test_a_class_is_a_word_with_no_profile_and_its_checks_are_places():
    assert L.class_name('C', '1', 'C') == 'C1C' and L.class_name('C', None, 'C') is None
    assert L.class_locations('C1C') == ('#C', 'V1#C', 'C#')             # CVC, CCVC …
    assert L.class_locations('C1V') == ('#C', 'V#')                     # CV, CCV
    assert L.class_locations('V2V') == ('#V', 'C1#V', 'V#')             # VCV …
    assert L.class_locations('V1V') == ('#V',)                          # V or VV: end unknown
    assert L.class_locations('V1C') == ('#V', 'C#')
    assert L.pool_checks('C1C') == {'#C': '#C', 'V1#C': 'V1#C', 'C#': 'C#'}
    assert L.check_location('C1C', 'C#') == 'C#' and L.check_location('C1C', 'V#') is None
    assert L.members('C#', ['CVC', 'C1C', 'C1V']) == [('CVC', 'C2'), ('C1C', 'C#')]


def test_an_edge_stands_while_the_primitives_give_it():
    assert L.edge_ok('#C', 'C', 'V') and not L.edge_ok('#C', 'V', 'V')
    assert L.edge_ok('C#', 'C', 'C') and not L.edge_ok('C#', 'C', 'V')
    assert L.edge_ok('V1#C', 'C', None) and not L.edge_ok('C1#V', 'C', None)
    assert L.edge_ok('#C', None, None) and L.edge_ok('#C', '?', '')    # unknown: no say
    assert L.edge_ok('V2#C', 'V', 'V')                                  # inside: the profile says


def test_the_locations_a_word_has():
    assert L.locations_of_word('CVC', 'C', 'C') == {'#C', 'V1#C', 'C#', 'C1=C2 apart'}
    assert L.locations_of_word('CVC', 'C', 'V') == {'#C', 'V1#C', 'C1=C2 apart'}
    assert L.locations_of_word(None, 'C', 'C', '1') == {'#C', 'V1#C', 'C#'}
    assert L.locations_of_word(None, 'C', 'C', None) is None             # can't tell


def test_split_and_merge():
    keep, pool = L.split_codes('CVC', ['C1=k', 'V1=a', 'C2=n', 'C#=n', 'Isolation=1'])
    assert keep == ['Isolation=1'] and pool == {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    keep, pool = L.split_codes('CVVC', ['V1=V2=a', 'V2 CVV_=e', 'V2=e'])
    assert keep == ['V1=V2=a'] and pool == {'V2 CVV_': 'e'}             # old location code dropped
    stored = {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    assert L.merge_codes('CVC', ['Isolation=1'], stored) == [
        'Isolation=1', 'C1=k', 'V1=a', 'C2=n']
    assert L.merge_codes('CVCVC', [], stored) == ['C1=k', 'V1=a', 'C3=n']  # same places
    assert L.merge_codes('CVC', ['C1=x', 'C2=y'], {'C#': 'n'}) == ['C1=x', 'C2=n']   # legacy
    assert L.merge_codes('CVC', [], stored, ok=lambda l: l != 'C#') == ['C1=k', 'V1=a']


# --- on a real LIFT sense (io_put.lift.Sense) --------------------------------

def _prims(s, initial, final, syls='1'):
    s.annotationvaluebyftypelang('lc', ANALANG, '#_', initial)
    s.annotationvaluebyftypelang('lc', ANALANG, '_#', final)
    s.annotationvaluebyftypelang('lc', ANALANG, 'syls', syls)


def test_a_write_splits_and_a_read_merges(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')                                    # kan, CVC
    _prims(eye, 'C', 'C')
    eye.verificationtextvalue('CVC', 'lc', value=['C1=k', 'V1=a', 'C2=n', 'C1=C2=NA'])
    assert eye.verificationtextvalue('CVC', 'lc', raw=True) == []
    assert eye.poolverification('lc') == {'#C': 'k', 'V1#C': 'a', 'C#': 'n',
                                          'C1=C2 apart': 'NA'}
    assert sorted(eye.verificationtextvalue('CVC', 'lc')) == sorted(
        ['C1=k', 'V1=a', 'C2=n', 'C1=C2=NA'])
    assert eye.cvverificationforcheck('lc', 'C2') == 'n'
    db.write()
    again = sense(reload_lift(db), 'eye')
    assert again.poolverification('lc')['C#'] == 'n'
    assert 'CVC lc verification' not in again.fields


def test_removing_a_code_removes_its_location(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    eye.verificationtextvalue('CVC', 'lc', value=['C1=k', 'C2=n'])
    eye.rmverificationvalue('CVC', 'lc', 'C2=n')
    assert eye.poolverification('lc') == {'#C': 'k'}
    eye.verificationtextvalue('CVC', 'lc', value=[])
    assert 'lc pool verification' not in eye.fields


def test_codes_survive_a_profile_change_where_the_place_stays(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    eye.verificationtextvalue('CVC', 'lc', value=['C1=k', 'V1=a', 'C2=n'])
    eye.clear_profile_verification('CVC', 'lc')               # what a profile change does
    assert sorted(eye.verificationtextvalue('CVCVC', 'lc')) == ['C1=k', 'C3=n', 'V1=a']
    _prims(eye, 'C', 'V')                                     # C1C → C1V: a real change for C#
    assert 'C#' not in eye.poolverification('lc')
    assert eye.prune_pool_verification('lc') == ['C#=n']
    assert eye.poolverification('lc', valid_only=False) == {'#C': 'k', 'V1#C': 'a'}


def test_codes_without_a_location_stay_in_the_profile_field(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    house = sense(db, 'house')                                # tama, CVCV: 'Isolation=1' already
    _prims(house, 'C', 'V', '2')
    house.verificationtextvalue('CVCV', 'lc', value=house.verificationtextvalue(
                                'CVCV', 'lc') + ['C2=m', 'V2=a', 'C1=t'])
    assert house.verificationtextvalue('CVCV', 'lc', raw=True) == ['Isolation=1']
    assert house.poolverification('lc') == {'C2#C': 'm', 'V#': 'a', '#C': 't'}


def test_the_primitive_and_class_fields_are_untouched(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    eye.primitiveverification('lc', value=['#_=C', '_#=C'])
    assert eye.primitiveverification('lc') == ['#_=C', '_#=C']
    eye.verificationtextvalue('C1C', 'lc', value=['lc=CVC'])  # the σ profile sort's own field
    assert eye.verificationtextvalue('C1C', 'lc') == ['lc=CVC']
    assert eye.poolverification('lc') == {}


# --- edge groups named by place ---------------------------------------------

def test_an_edge_group_is_stored_under_its_place(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')                                    # CVC
    _prims(eye, 'C', 'C')
    eye.annotationvaluebyftypelang('lc', ANALANG, 'C2', 'n')
    assert eye.annotationvaluebyftypelang('lc', ANALANG, 'C#', raw=True) == 'n'
    assert eye.annotationvaluebyftypelang('lc', ANALANG, 'C2', raw=True) is None
    assert eye.annotationvaluebyftypelang('lc', ANALANG, 'C2') == 'n'
    d = eye.annotationvaluedictbyftypelang('lc', ANALANG)
    assert d.get('C2') == 'n' and 'C#' not in d and d.get('#_') == 'C'
    assert 'C2' in eye.annotationkeysbyftypelang('lc', ANALANG)


def test_an_old_check_named_group_is_read_and_moves_on_write(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    eye.annotationvaluebyftypelang('lc', ANALANG, 'C2', 'n', raw=True)   # written before
    assert eye.annotationvaluebyftypelang('lc', ANALANG, 'C2') == 'n'
    eye.annotationvaluebyftypelang('lc', ANALANG, 'C2', 'm')
    assert eye.annotationvaluebyftypelang('lc', ANALANG, 'C#', raw=True) == 'm'
    assert eye.annotationvaluebyftypelang('lc', ANALANG, 'C2', raw=True) is None


def test_an_inner_group_keeps_its_check_name(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    dog = sense(db, 'dog')                                    # kalo, CVCV: C2 is inside
    _prims(dog, 'C', 'V', '2')
    dog.annotationvaluebyftypelang('lc', ANALANG, 'C2', 'l')
    assert dog.annotationvaluebyftypelang('lc', ANALANG, 'C2', raw=True) == 'l'


def _fake(db, **extra):
    return SimpleNamespace(program=SimpleNamespace(
        db=db, params=SimpleNamespace(ftype=lambda: 'lc'),
        maybewrite=lambda definitely=False: None), **extra)


def test_load_moves_codes_and_names_groups_by_place(tmp_path, monkeypatch):
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    # as written before: check codes + a pooled location code in CVC's field; check-named groups
    eye.verificationtextvalue('CVC', 'lc', raw=True, value=['C1=k', 'C2=n', 'C#=n'])
    for check, group in (('C1', 'k'), ('C2', 'n')):
        eye.annotationvaluebyftypelang('lc', ANALANG, check, group, raw=True)
    go = sense(db, 'go')                                     # dop, CVC: its end is a V now
    _prims(go, 'C', 'V')
    go.poolverification('lc', value={'#C': 'd', 'C#': 'p'})
    go.annotationvaluebyftypelang('lc', ANALANG, 'C#', 'p', raw=True)
    fake = _fake(db)
    fake.name_edge_groups_by_place = lambda s, f, c=None: ProfileAnalyzer.name_edge_groups_by_place(
        fake, s, f, c)
    moved, dropped = ProfileAnalyzer.move_pool_verifications(fake, 'lc')
    assert (moved, dropped) == (1, 1)
    assert 'CVC lc verification' not in eye.fields
    assert eye.poolverification('lc') == {'#C': 'k', 'C#': 'n'}
    raw = lambda s, n: s.annotationvaluebyftypelang('lc', ANALANG, n, raw=True)
    assert (raw(eye, '#C'), raw(eye, 'C#'), raw(eye, 'C1'), raw(eye, 'C2')) == ('k', 'n', None, None)
    assert go.poolverification('lc', valid_only=False) == {'#C': 'd'}
    assert raw(go, 'C#') is None                              # a place it no longer has
    assert ProfileAnalyzer.move_pool_verifications(fake, 'lc') == (0, 0)   # once


def test_the_load_carry_keeps_pool_codes_a_profile_field_never_held(tmp_path, monkeypatch):
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')                                    # CVC
    _prims(eye, 'C', 'C')
    eye.poolverification('lc', value={'#C': 'k', 'V1#C': 'a', 'C#': 'n'})
    eye.verificationtextvalue('CVCC', 'lc', raw=True, value=['C1=k', 'C2=x'])   # left behind
    fake = _fake(db, profilelegit=['̃', 'N', 'G', 'S', 'D', 'C', 'Ṽ', 'V', 'ʔ', 'ː', '̀',
                                   '=', '<', '.'])
    ProfileAnalyzer.carry_location_verifications(fake, 'lc')
    assert eye.poolverification('lc') == {'#C': 'k', 'V1#C': 'a', 'C#': 'n'}
    assert 'CVCC lc verification' not in eye.fields


def test_status_reads_pool_codes_and_place_named_groups(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    for gloss in ('eye', 'stone'):                            # kan, tob: CVC Nouns
        s = sense(db, gloss)
        _prims(s, 'C', 'C')
        s.annotationvaluebyftypelang('lc', ANALANG, 'C2', 'n')
        s.verificationtextvalue('CVC', 'lc', value=['C2=n'])
    db.load_ps_profiles('lc')
    assert 'n' in db.verified_groups_by_ps_profile('lc')['Noun']['CVC']['C2']


# --- a word with no profile, in the edge pools by its class ------------------

def test_class_verification_uses_the_pool_field_not_the_sigma_field(tmp_path, monkeypatch):
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    _prims(eye, 'C', 'C')
    eye.verificationtextvalue('C1C', 'lc', value=['lc=CVC'])  # σ's
    assert eye.classverification('C1C', 'lc', value=['#C=k', 'C#=n', 'V#=x']) == ['#C=k', 'C#=n']
    assert eye.poolverification('lc') == {'#C': 'k', 'C#': 'n'}
    assert eye.verificationtextvalue('C1C', 'lc') == ['lc=CVC']          # σ's, untouched
    eye.classverification('C1C', 'lc', value=['#C=k'])
    assert eye.poolverification('lc') == {'#C': 'k'}


def test_cull_keeps_a_class_members_node():
    """The status clean-up drops nodes whose profile no word has (db.ps_profiles); a class
    ('C2V') is never there, and dropping it lost its verified groups every lap — a one-word
    group with no profile was re-verified forever (Kent 2026-12-04, 'ay')."""
    from types import SimpleNamespace as NS
    from test_status_dict import make_status
    sd, prog = make_status({'V': {'Noun': {
        'C2V': {'V1#C': {'groups': ['ay'], 'done': ['ay']}},
        'CVVC': {'V1': {'groups': ['e'], 'done': []}}}}})
    prog.db = NS(ps_profiles={'Noun': {'CVC'}})
    sd.cull()
    assert sd['V']['Noun']['C2V']['V1#C']['done'] == ['ay']
    assert 'CVVC' not in sd['V']['Noun']                      # a real profile nobody has: gone


def test_a_word_with_no_profile_finds_its_place_in_a_pool(tmp_path, monkeypatch):
    from backend.core.categories import Categories
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')
    eye.cvprofilevalue('lc', False)                            # no profile any more
    _prims(eye, 'C', 'C')
    task = SimpleNamespace(cvt='C', program=SimpleNamespace(
        params=SimpleNamespace(ftype=lambda: 'lc'), sorting_pooled=True,
        slices=SimpleNamespace(profile=lambda: 'CVC', ps=lambda: 'Noun')))
    task.pooled_location = lambda check=None, profile=None: Categories.pooled_location(
        task, check, profile)
    assert Categories.word_slot(task, eye, 'C2', 'CVC') == ('C#', 'C1C')
    assert Categories.word_slot(task, eye, 'C1', 'CVC') == ('#C', 'C1C')
    assert Categories.segverification(task, eye, 'C1C', 'lc', value=['C#=n']) == ['C#=n']
    assert eye.poolverification('lc') == {'C#': 'n'}
