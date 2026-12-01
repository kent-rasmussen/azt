"""SliceDict.resync_from_db: the sort slices follow db.sensesbyps_profile.

Kent 2026-12-01: status is rebuilt from db.sensesbyps_profile on every refresh, the
slices only at LIFT load, so a word profiled mid-session counted as a member of a
verified group that no slice reader could find (the macrosort item with no example).
"""
import pytest

analysis = pytest.importorskip("backend.core.analysis")


class _Params:
    def cvt(self):
        return 'C'


class _Program:
    def __init__(self, fresh, shared):
        self.params = _Params()
        self.db = type('DB', (), {'sensesbyps_profile': fresh, 'analangs': ['en'],
                                  'analang': 'en'})()
        self.profiles = type('P', (), {'profilesbysense': shared})()


def _slices(program, current):
    s = analysis.SliceDict.__new__(analysis.SliceDict)
    dict.__init__(s)
    s.program = program
    s._adhoc = {}
    s._profilesbysense = current
    s._ps, s._profile = 'Noun', 'CVC'
    s.updateslices()
    s.makesensesbyps()
    s.renewsenses()
    return s


def test_word_profiled_mid_session_joins_its_slice():
    a, b, ewe = object(), object(), object()
    noun = {'CVC': [a, b]}
    current = {'Noun': noun}
    shared = {'Noun': noun, 'analang': 'en', 'ftype': 'lc'}
    fresh = {'Noun': {'CVC': [a, b, ewe], 'VCV': []}}
    program = _Program(fresh, shared)
    s = _slices(program, current)
    assert ewe not in s.senses(ps='Noun', profile='CVC')
    s.resync_from_db()
    assert ewe in s.senses(ps='Noun', profile='CVC')
    assert ewe in s._senses                      # current slice renewed
    assert s[('CVC', 'Noun')] == 3               # counts follow
    assert shared['Noun'] is s._profilesbysense['Noun']  # analyzer stays in step
    assert ewe in shared['Noun']['CVC']


def test_word_that_left_a_profile_leaves_its_slice_and_count():
    a, gone = object(), object()
    current = {'Noun': {'CVC': [a, gone], 'CV': [gone]}}
    fresh = {'Noun': {'CVC': [a]}}
    s = _slices(_Program(fresh, {}), current)
    s.resync_from_db()
    assert gone not in s.senses(ps='Noun', profile='CVC')
    assert ('CV', 'Noun') not in s               # stale count dropped
    assert s[('CVC', 'Noun')] == 1


def test_no_change_is_a_no_op():
    a = object()
    current = {'Noun': {'CVC': [a]}}
    s = _slices(_Program({'Noun': {'CVC': [a]}}, {}), current)
    before = s._senses
    s.resync_from_db()
    assert s._senses is before                   # nothing rebuilt
