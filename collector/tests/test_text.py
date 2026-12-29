from radark.models import Kind, Level, Mode, Opportunity
from radark.text import content_hash, html_to_text


def test_html_to_text_unescapes_double_escaped_html():
    s = "&lt;div class=&quot;x&quot;&gt;&lt;h2&gt;About Wolt&lt;/h2&gt;&lt;p&gt;We&amp;rsquo;re hiring&lt;br&gt;now&lt;/p&gt;&lt;/div&gt;"
    out = html_to_text(s)
    assert "About Wolt" in out and "We’re hiring" in out and "now" in out
    assert "<" not in out and "&" not in out


def test_html_to_text_keeps_paragraph_breaks_and_handles_none():
    assert html_to_text("<p>a</p><p>b</p>") == "a\n\nb"
    assert html_to_text(None) == ""


def test_content_hash_ignores_case_and_spacing():
    assert content_hash("Data  Intern", "ACME", "Berlin") == content_hash("data intern", "acme", " berlin ")
    assert content_hash("Data Intern", "ACME", "Berlin") != content_hash("Data Intern", "ACME", "Paris")


def test_opportunity_build_sets_id_and_hash_and_truncates():
    o = Opportunity.build(source="x", source_id="1", kind=Kind.internship, title="T", organization="O",
                          description="a" * 30000, url="https://e.x", location=None, mode=Mode.remote, level=Level.internship)
    assert o.id == "x:1" and len(o.description) == 20000 and len(o.content_hash) == 64


def test_html_to_text_skips_script_and_style():
    s = "<style>.a{color:red}</style><p>Hello</p><script>var x = '<b>no</b>';</script><p>World</p>"
    assert html_to_text(s) == "Hello\n\nWorld"


def test_opportunity_build_strips_control_chars():
    o = Opportunity.build(source="x", source_id="1", kind=Kind.internship, title="Da\x00ta\x07 Intern",
                          organization="AC\x00ME", description="line1\n\tline2\x00\x1b end\r",
                          url="https://e.x", location="Ber\x00lin", mode=Mode.remote, level=Level.internship)
    assert (o.title, o.organization, o.location) == ("Data Intern", "ACME", "Berlin")
    assert o.description == "line1\n\tline2 end"
    assert o.content_hash == content_hash("Data Intern", "ACME", "Berlin")
    none = Opportunity.build(source="x", source_id="2", kind=Kind.internship, title="T", url="https://e.x")
    assert none.organization is None and none.location is None
