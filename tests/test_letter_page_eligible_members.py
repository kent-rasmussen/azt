"""Letters are judged whole, from groups that can be judged now (Kent 2026-12-16: a group sent to
be reverified came back on the letter page, as glyph membership outlives verification)."""
from types import SimpleNamespace as NS
from backend.core.alphabet import Alphabet


def fake(members, present, verified=()):
    a = NS(items_present=set(present), saved=0)
    d = {'V': set(verified)}
    a.glyph_members = lambda: members
    a.glyphs = lambda: set(members)
    a.glyphdict = lambda: d
    a.eligible_members = lambda g: Alphabet.eligible_members(a, g)
    a.all_members_eligible = lambda g: Alphabet.all_members_eligible(a, g)
    a.mark_glyph_not_done = lambda g, cvt: d[cvt].remove(g)
    a.save_settings = lambda: setattr(a, 'saved', a.saved + 1)
    return a


def test_an_unverified_member_is_left_off_its_letter():
    members = {'u': {'Noun_CV_lc_V1_u', 'Noun_CVCVC_lc_V2_u'}}
    a = fake(members, present={'Noun_CV_lc_V1_u'})
    assert Alphabet.eligible_members(a, 'u') == {'Noun_CV_lc_V1_u'}
    assert members['u'] == {'Noun_CV_lc_V1_u', 'Noun_CVCVC_lc_V2_u'}   # membership kept


def test_a_letter_waits_until_every_member_is_verified():
    members = {'u': {'Noun_CV_lc_V1_u', 'Noun_CVCVC_lc_V2_u'}, 'o': {'Noun_CV_lc_V1_o'}}
    a = fake(members, present={'Noun_CV_lc_V1_u', 'Noun_CV_lc_V1_o'})
    assert Alphabet.glyphstoverify(a) == {'o'}
    a.items_present.add('Noun_CVCVC_lc_V2_u')                         # verified again
    assert Alphabet.glyphstoverify(a) == {'o', 'u'}


def test_a_verified_letter_with_an_unverified_member_is_heard_again():
    members = {'u': {'Noun_CV_lc_V1_u', 'Noun_CVCVC_lc_V2_u'}, 'o': {'Noun_CV_lc_V1_o'}}
    a = fake(members, present={'Noun_CV_lc_V1_u', 'Noun_CV_lc_V1_o'}, verified={'u', 'o'})
    assert Alphabet.unverify_letters_with_ineligible_members(a) == ['u']
    assert a.glyphdict() == {'V': {'o'}} and a.saved == 1
