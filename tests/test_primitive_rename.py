"""The syllable-prep primitives are '#_' and '_#' (Kent 2026-12-04).

Until then the word-initial and word-final C/V primitives were keyed '#C' and
'C#'. The KEY now says WHERE and the VALUE ('C'/'V') says WHAT, which frees
'#C', 'C#', '#V', 'V#' to name the segments' own sort groups (pooled LOCATIONS,
backend/core/locations.py). Three stored places carried the old keys, and each
migrates once, on load:
  - the LIFT: the '<ftype>' form's '#C'/'C#' annotations holding 'C'/'V', and
    the '#C=…'/'C#=…' codes in '<ftype> primitive verification'
    (ProfileAnalyzer.migrate_primitive_keys);
  - the status JSON: check keys under status['σ'] (settings.migrate_status);
  - the saved 'check' setting (settings.migrate_check_setting).
"""
from types import SimpleNamespace

import pytest

from tonefixture import ANALANG, load_lift, sense


def _analyzer(db):
    writes = []
    fake = SimpleNamespace(program=SimpleNamespace(
        db=db, params=SimpleNamespace(ftype=lambda: 'lc'),
        maybewrite=lambda definitely=False: writes.append(definitely)))
    return fake, writes


def _names(s):
    """Annotation names on the lc analang form, as in the XML."""
    form = s.ftypes['lc'].forms[ANALANG]
    return [a.get('name') for a in form.findall('annotation')]


def _raw(s, name):
    return s.annotationvaluebyftypelang('lc', ANALANG, name, raw=True)


# --- the LIFT ----------------------------------------------------------------

def test_the_lift_migrates_once(tmp_path, monkeypatch):
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    dog = sense(db, 'dog')                                  # kalo, CVCV
    for name, value in (('#C', 'C'), ('C#', 'V'), ('syls', '2')):
        dog.annotationvaluebyftypelang('lc', ANALANG, name, value, raw=True)
    dog.primitiveverification('lc', value=['#C=C', 'C#=V', 'syls=2'])
    fake, writes = _analyzer(db)

    assert ProfileAnalyzer.migrate_primitive_keys(fake, 'lc') == (2, 1)
    assert writes == [True]
    assert _raw(dog, '#_') == 'C' and _raw(dog, '_#') == 'V'
    assert _raw(dog, 'syls') == '2'
    assert '#C' not in _names(dog) and 'C#' not in _names(dog), \
        "the old annotation ELEMENT goes, not just its value"
    assert dog.primitiveverification('lc') == ['#_=C', '_#=V', 'syls=2']

    # idempotent: a second run finds nothing and writes nothing
    assert ProfileAnalyzer.migrate_primitive_keys(fake, 'lc') == (0, 0)
    assert writes == [True]
    assert dog.primitiveverification('lc') == ['#_=C', '_#=V', 'syls=2']


def test_a_location_group_is_not_a_primitive(tmp_path, monkeypatch):
    """'#C' holding a group name ('k') is the word-initial consonants' SORT
    GROUP (a location), not an old primitive: left exactly as it is."""
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    eye = sense(db, 'eye')                                  # kan, CVC
    eye.annotationvaluebyftypelang('lc', ANALANG, '#C', 'k', raw=True)
    eye.annotationvaluebyftypelang('lc', ANALANG, 'C#', 'n', raw=True)
    fake, writes = _analyzer(db)
    assert ProfileAnalyzer.migrate_primitive_keys(fake, 'lc') == (0, 0)
    assert not writes
    assert _raw(eye, '#C') == 'k' and _raw(eye, 'C#') == 'n'
    assert _raw(eye, '#_') is None and _raw(eye, '_#') is None


def test_a_new_primitive_already_there_is_not_overwritten(tmp_path, monkeypatch):
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    go = sense(db, 'go')                                    # dop, CVC
    go.annotationvaluebyftypelang('lc', ANALANG, '#_', 'C', raw=True)
    go.annotationvaluebyftypelang('lc', ANALANG, '#C', 'V', raw=True)
    fake, _writes = _analyzer(db)
    ProfileAnalyzer.migrate_primitive_keys(fake, 'lc')
    assert _raw(go, '#_') == 'C'
    assert _raw(go, '#C') == 'V', "the spec moves only into an ABSENT '#_'"


def test_codes_old_and_new_collapse_to_one(tmp_path, monkeypatch):
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    see = sense(db, 'see')
    see.primitiveverification('lc', value=['#_=C', '#C=C', 'syls=2'])
    fake, _writes = _analyzer(db)
    assert ProfileAnalyzer.migrate_primitive_keys(fake, 'lc') == (0, 1)
    assert see.primitiveverification('lc') == ['#_=C', 'syls=2']


def test_legacy_slice_annotations_are_left_alone(tmp_path, monkeypatch):
    from backend.core.profiles import ProfileAnalyzer
    db = load_lift(tmp_path, monkeypatch)
    eat = sense(db, 'eat')
    eat.annotationvaluebyftypelang('lc', ANALANG, '#C-slice', '1', raw=True)
    eat.annotationvaluebyftypelang('lc', ANALANG, 'C#-slice', '2', raw=True)
    fake, _writes = _analyzer(db)
    ProfileAnalyzer.migrate_primitive_keys(fake, 'lc')
    assert _raw(eat, '#C-slice') == '1' and _raw(eat, 'C#-slice') == '2'


def test_rename_primitive_code():
    from backend.core.analysis_inputs import rename_primitive_code as r
    assert r('#C=C') == '#_=C' and r('C#=V') == '_#=V'
    assert r('syls=2') == 'syls=2' and r('#_=C') == '#_=C'
    assert r('V1#C=a') == 'V1#C=a' and r('#C') == '#C'


# --- the status JSON ---------------------------------------------------------

def test_the_status_keys_migrate_once():
    settings = pytest.importorskip('settings')
    st = {'σ': {'*': {'C-1-C': {'#C': {'groups': ['C'], 'done': ['C']},
                               'C#': {'groups': ['V']},
                               'syls': {'groups': ['1']}}},
                'Noun': {'whole': {'#_': {'new': 1}, '#C': {'old': 1}}}},
          'CV': {'Noun': {'CVC': {'#C': {'groups': ['k']}}}}}
    assert settings.migrate_primitive_status_keys(st) is True
    node = st['σ']['*']['C-1-C']
    assert node['#_'] == {'groups': ['C'], 'done': ['C']}
    assert node['_#'] == {'groups': ['V']}
    assert '#C' not in node and 'C#' not in node and 'syls' in node
    assert st['σ']['Noun']['whole'] == {'#_': {'new': 1}}, "both: the new key wins"
    assert st['CV']['Noun']['CVC'] == {'#C': {'groups': ['k']}}, \
        "only the syllable tier: '#C' elsewhere is a location"
    assert settings.migrate_primitive_status_keys(st) is False, "idempotent"


def test_status_with_nothing_to_migrate():
    settings = pytest.importorskip('settings')
    assert settings.migrate_primitive_status_keys(None) is False
    assert settings.migrate_primitive_status_keys({}) is False
    assert settings.migrate_primitive_status_keys({'σ': {'*': {'p': {'syls': {}}}}}) is False


def test_migrate_status_runs_the_tier_rename_first():
    settings = pytest.importorskip('settings')
    st = {'S': {'*': {'p': {'#C': {'done': ['C']}}}}}
    assert settings.migrate_status(st) is True
    assert st == {'σ': {'*': {'p': {'#_': {'done': ['C']}}}}}


# --- the saved 'check' setting -----------------------------------------------

def test_a_saved_primitive_check_is_renamed():
    settings = pytest.importorskip('settings')
    m = settings.migrate_check_setting
    assert m('#C', 'σ') == '#_' and m('C#', 'σ') == '_#'
    assert m('#C', None) == '#_', "no tier restored yet: still the old primitive"
    assert m('#C', 'CV') == '#C', "a location on another tier"
    assert m('syls', 'σ') == 'syls' and m('#_', 'σ') == '#_'
