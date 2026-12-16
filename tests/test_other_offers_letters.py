"""Sort page 'Other …' offers letters already decided before a number (Kent 2026-12-03)."""
from types import SimpleNamespace as NS
from frontend.sort_buttons import SortButtonFrame
from backend.core.categories import Categories


def frame(glyphs, groups, macrosort=False, cvt='V'):
    return NS(macrosort=macrosort, cvt=cvt, groups=groups, groupvars={g: None for g in groups},
              program=NS(alphabet=NS(glyphs=lambda: list(glyphs))))


def test_letters_not_on_the_page_are_offered():
    f = frame(['u', 'o', 'i', '3', 'NA'], ['o', '1'])
    assert SortButtonFrame.letters_for_new_group(f) == ['i', 'u']


def test_no_letters_on_letter_pages_or_tone():
    assert SortButtonFrame.letters_for_new_group(frame(['u'], [], macrosort=True)) == []
    assert SortButtonFrame.letters_for_new_group(frame(['u'], [], cvt='T')) == []


def test_a_named_group_is_added_like_a_number():
    stored = []
    groups = ['o', '1']

    class Status:
        def groups(self, g=None, **kw):
            if g is not None:
                groups[:] = g
            return list(groups)

        def store(self):
            stored.append(1)

    s = NS(program=NS(status=Status()))
    assert Categories.add_named_group(s, 'u') == 'u'
    assert groups == ['o', '1', 'u'] and stored == [1]
